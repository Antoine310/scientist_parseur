"""Binary transfer coordinates relative to the immediate operand only."""
from collections import Counter

from .bit_widths import conversion_mode
from .native_census import census

TARGETS = {"conversion", "element_select", "range_select"}


class Refusal(ValueError):
    pass


def interval(left, right, stride, kind, a, b, width):
    if kind == "Simple":
        if a != b and (a < b) != (left < right):
            raise Refusal("reversed")
        lo, hi = sorted((a, b))
    elif kind == "Element":
        lo = hi = a
    elif kind in ("IndexedUp", "IndexedDown") and b > 0:
        lo = a if kind == "IndexedUp" else a - b + 1
        hi = lo + b - 1
    else:
        raise Refusal("unsupported_range")
    if lo < min(left, right) or hi > max(left, right):
        raise Refusal("outside")
    if stride <= 0 or width != (hi - lo + 1) * stride:
        raise Refusal("span")
    return min(abs(lo - right), abs(hi - right)) * stride


def index(expr):
    val = expr.constant
    if val is None or not expr.type.isIntegral:
        raise Refusal("unresolved")
    if val.hasUnknown():
        raise Refusal("unknown")
    if expr.type.bitWidth > 128:
        raise Refusal("index_budget")
    return int(val.value)


def describe(family, node):
    src = node.operand.type if family == "conversion" else node.value.type
    dst = node.type
    if not (src.isIntegral and dst.isIntegral and src.bitWidth and dst.bitWidth):
        raise Refusal("non_integral")
    m, n = src.bitWidth, dst.bitWidth
    if family == "conversion":
        kind = node.conversionKind.name
        if kind not in ("Explicit", "Implicit", "Propagated"):
            raise Refusal("conversion_kind")
        # Only the binary subdomain is modeled, even for four-state operands.
        if n > m and src.isSigned != dst.isSigned:
            raise Refusal("conversion_extension_signedness_ambiguous")
        mode = conversion_mode((m-1, 0, src.isSigned, False), (n-1, 0, dst.isSigned, False))
        return dict(kind=kind, source=m, target=n, signed_in=src.isSigned, signed_out=dst.isSigned,
                    four_in=src.isFourState, four_out=dst.isFourState, mode=mode)
    rng = src.fixedRange
    stride, remainder = divmod(m, abs(rng.left - rng.right) + 1)
    if remainder:
        raise Refusal("stride")
    if family == "element_select":
        kind, a, b = "Element", index(node.selector), None
    else:
        kind, a, b = node.selectionKind.name, index(node.left), index(node.right)
    detail = dict(kind=kind, source=m, target=n, left=rng.left, right=rng.right, a=a, b=b)
    try:
        detail["offset"] = interval(rng.left, rng.right, stride, kind, a, b, n)
    except Refusal as exc:
        detail["refusal"] = str(exc)
    return detail


def positions(design, root, reference):
    items, totals = {}, Counter()

    def observe(path, slot, family, node):
        if family not in TARGETS:
            return
        try:
            fact = describe(family, node)
        except Refusal as exc:
            fact = dict(refusal=str(exc))
        totals[family, fact.get("refusal", "mapped")] += 1
        items.setdefault(path, []).append(dict(slot=slot, **fact))

    if census(design, root, observe=observe) != reference:
        raise ValueError("changed native reference")
    return dict(schema="native_binary_positions_v1", configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], items=items,
                totals={f: {reason: n for (k, reason), n in totals.items() if k == f} for f in TARGETS})
