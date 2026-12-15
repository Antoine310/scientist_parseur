"""Disjoint native residual contracts, preserving the strict binding view."""
from collections import Counter

from .native_positions import Refusal
from .native_slices import signal_path, slices


def classify(port, expr, parent, reason):
    formal = port.type
    if reason == "type_mismatch":
        actual = expr.left if port.direction.name == "Out" else expr
        source = actual.type
        supported = {"PackedArrayType", "PackedStructType"}
        if (formal.canonicalType.kind.name not in supported or source.canonicalType.kind.name not in supported
                or not source.isEquivalent(formal) or source.bitWidth != formal.bitWidth
                or source.isSigned != formal.isSigned or source.isFourState != formal.isFourState):
            raise Refusal("different_layout_contract")
        return dict(status="equivalent_bits", signed=formal.isSigned, four_state=formal.isFourState,
                    actual_kind=source.canonicalType.kind.name, formal_kind=formal.canonicalType.kind.name,
                    **signal_path(port, actual, parent))
    if reason == "expression_UnbasedUnsizedIntegerLiteral" and port.direction.name == "In":
        token = str(expr.syntax).strip()
        if (token not in ("'0", "'1") or expr.value.hasUnknown or not formal.isIntegral
                or not 0 < formal.bitWidth <= 65536 or expr.value.bitWidth != formal.bitWidth):
            raise Refusal("unknown_fill")
        bit = int(token[-1])
        if int(expr.value) % (1 << formal.bitWidth) != bit * ((1 << formal.bitWidth)-1):
            raise ValueError("literal expansion mismatch")
        return dict(status="fill", token=token, bit=bit, width=formal.bitWidth)
    if expr is None and port.direction.name == "Out":
        return dict(status="output_without_expression")
    return dict(status="unresolved", reason=reason)


def residual(design, hierarchy, census, ports, prior):
    pending = {(r["instance"], r["slot"]): r["refusal"] for r in prior["items"] if "refusal" in r}
    rows = []

    def inspect(path, slot, port, expr, parent):
        reason = pending.pop((path, slot), None)
        if reason is None:
            return
        try:
            data = classify(port, expr, parent, reason)
        except Refusal as exc:
            data = dict(status="unresolved", reason=str(exc))
        rows.append(dict(instance=path, slot=slot, previous=reason, **data))

    if slices(design, hierarchy, census, ports, inspect=inspect) != prior or pending:
        raise ValueError("changed slice reference")
    return dict(schema="native_port_residual_v1", configuration_id=census["configuration_id"],
                population_sha256=census["population_sha256"], items=rows,
                totals=dict(Counter(r["status"] for r in rows)))
