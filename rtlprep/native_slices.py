"""Non-overlapping extension of native direct bindings for static selections."""
from collections import Counter

from .native_bindings import bindings, direct
from .native_positions import Refusal, describe, index

KINDS = {"ElementSelect", "RangeSelect", "MemberAccess"}


def step(expr):
    from pyslang import ast
    base = expr.value.type.canonicalType
    if isinstance(base, ast.FixedSizeUnpackedArrayType) and expr.kind.name == "ElementSelect":
        rng = base.fixedRange
        i = index(expr.selector)
        if not min(rng.left, rng.right) <= i <= max(rng.left, rng.right):
            raise Refusal("outside_array")
        return dict(kind="array", left=rng.left, right=rng.right, index=i)
    if expr.kind.name == "MemberAccess":
        if not isinstance(base, ast.PackedStructType) or not isinstance(expr.member, ast.FieldSymbol):
            raise Refusal("unsupported_member")
        fields = [f for f in base if isinstance(f, ast.FieldSymbol)]
        if expr.member not in fields or not expr.type.isMatching(expr.member.type):
            raise Refusal("member_type")
        return dict(kind="field", source=base.bitWidth, target=expr.type.bitWidth,
                    field=expr.member.name, offset=expr.member.bitOffset,
                    layout=[[f.name, f.type.bitWidth] for f in fields])
    family = "element_select" if expr.kind.name == "ElementSelect" else "range_select"
    data = describe(family, expr)
    if "refusal" in data:
        raise Refusal(data["refusal"])
    return data


def resolve(port, expr, parent):
    from pyslang import ast
    if port.direction.name == "Out":
        expr = expr.left  # direct() already checked the empty output adapter
    if not port.type.isIntegral or not port.type.isMatching(expr.type):
        raise Refusal("type_mismatch")
    return signal_path(port, expr, parent)


def signal_path(port, expr, parent):
    from pyslang import ast
    steps = []
    while expr.kind.name in KINDS:
        if len(steps) >= 32:
            raise Refusal("depth")
        steps.append(step(expr))
        expr = expr.value
    if not isinstance(expr, ast.NamedValueExpression) or expr.hasHierarchicalReference:
        raise Refusal("indirect_root")
    symbol = expr.symbol
    if not isinstance(symbol, (ast.NetSymbol, ast.VariableSymbol)):
        raise Refusal("not_signal")
    owner = symbol.parentScope.containingInstance
    if (owner is None or owner.hierarchicalPath != parent or not symbol.hierarchicalPath.startswith(parent+".")
            or not symbol.type.isMatching(expr.type)):
        raise Refusal("foreign_root")
    root = symbol.type
    for part in reversed(steps):
        if part["kind"] == "array":
            root = root.arrayElementType
        else:
            break
    if not root.isIntegral:
        raise Refusal("unpacked_root")
    return dict(signal=symbol.hierarchicalPath, root_width=root.bitWidth, width=port.type.bitWidth,
                offset=sum(s.get("offset", 0) for s in steps), steps=steps[::-1])


def slices(design, hierarchy, census, reference, *, inspect=None):
    delta = {}

    def observe(path, slot, port, expr, parent):
        if inspect is not None:
            inspect(path, slot, port, expr, parent)
        reason = direct(port, expr, parent).get("refusal")
        if reason in {"expression_" + k for k in KINDS}:
            try:
                delta[path, slot] = resolve(port, expr, parent)
            except Refusal as exc:
                delta[path, slot] = dict(refusal=str(exc))

    if bindings(design, hierarchy, census, observe=observe) != reference:
        raise ValueError("changed bindings")
    items = []
    for row in reference["items"]:
        if "refusal" in row:
            change = delta.pop((row["instance"], row["slot"]), {"refusal": row["refusal"]})
            items.append(dict(instance=row["instance"], slot=row["slot"], previous=row["refusal"], **change))
    if delta:
        raise ValueError("unmatched slices")
    return dict(schema="native_port_slices_v1", configuration_id=census["configuration_id"],
                population_sha256=census["population_sha256"], items=items,
                totals=dict(Counter(r.get("refusal", "mapped") for r in items)))
