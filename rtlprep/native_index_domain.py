"""Conditional bit coordinates for unresolved packed indices."""
from collections import Counter

from .native_census import census
from .native_positions import Refusal, describe, index, interval


def domain(node, family):
    element = family == "element_select"
    expr = node.selector if element else node.left
    kind = "Element" if element else node.selectionKind.name
    if kind not in ("Element", "IndexedUp", "IndexedDown") or expr.constant is not None:
        raise Refusal("unsupported_base")
    if not expr.type.isIntegral or not 1 <= expr.type.bitWidth <= 128:
        raise Refusal("index_type")
    size = 1 if element else index(node.right)
    src, dst = node.value.type, node.type
    left, right = src.fixedRange.left, src.fixedRange.right
    count = abs(left-right)+1
    stride, rem = divmod(src.bitWidth, count)
    if not src.isIntegral or not dst.isIntegral or rem or size <= 0 or stride*size != dst.bitWidth:
        raise Refusal("shape")
    bits, signed = expr.type.bitWidth, expr.type.isSigned
    data = dict(kind=kind, left=left, right=right, stride=stride, size=size,
                bits=bits, signed=signed, expression=expr.kind.name)
    if expr.kind.name == "IntegerLiteral":
        val = expr.value
        if val.hasUnknown or val.bitWidth != bits or val.isSigned != signed:
            raise Refusal("literal_type")
        value = int(val)
        try:
            offset = interval(left, right, stride, kind, value, size, dst.bitWidth)
        except Refusal as exc:
            return dict(**data, status="refused", reason=str(exc), value=value)
        return dict(**data, status="literal", value=value, offset=offset)
    # The selector denotes the lowest numerical index except for -:.
    shift = size-1 if kind == "IndexedDown" else 0
    limit = 1 << (bits-int(signed))
    lo = max(-limit if signed else 0, min(left, right)+shift)
    hi = min(limit-1, max(left, right)-size+1+shift)
    if hi < lo:
        raise Refusal("no_complete_window")
    scale = stride if left >= right else -stride
    origin = (lo-shift if left >= right else lo-shift+size-1)
    return dict(**data, status="conditional", low=lo, high=hi,
                offset_at_low=(origin-right)*scale, scale=scale)


def domains(design, root, reference, positions):
    keys = ("configuration_id", "population_sha256")
    if any(positions[k] != reference[k] for k in keys):
        raise ValueError("unmatched positions")
    pending = {(path, r["slot"]) for path, rows in positions["items"].items()
               for r in rows if r.get("refusal") == "unresolved"}
    items = []

    def observe(path, slot, family, node):
        if family not in ("element_select", "range_select"):
            return
        try:
            describe(family, node)
        except Refusal as exc:
            if str(exc) == "unresolved" and (path, slot) not in pending:
                raise ValueError("missing index")
            if str(exc) != "unresolved":
                return
        else:
            return
        pending.remove((path, slot))
        try:
            fact = domain(node, family)
        except Refusal as exc:
            fact = dict(status="refused", reason=str(exc))
        items.append(dict(instance=path, slot=slot, **fact))

    if census(design, root, observe=observe) != reference or pending:
        raise ValueError("unmatched census")
    return dict(schema="native_index_domains_v1", items=items,
                totals=dict(Counter(r["status"] for r in items)), **{k: reference[k] for k in keys})
