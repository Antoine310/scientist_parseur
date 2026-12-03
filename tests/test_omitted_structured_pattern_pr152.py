import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.omitted_structured_pattern_candidates import field_source


def fixture():
    typ = "logic signed[31:0]"
    param = {"name": "K", "type": typ, "isLocal": True, "isPort": False, "isBody": True,
             "value": "3", "initializer": {"kind": "Conversion", "type": typ,
                                           "operand": {"kind": "IntegerLiteral", "type": "int", "value": "3"}}}
    base = {"kind": "NamedValue", "type": "logic[31:0]", "symbol": "1 data"}
    selector = {"kind": "NamedValue", "type": typ, "symbol": "2 K", "constant": "3"}
    expr = {"kind": "ElementSelect", "type": "logic", "value": base, "selector": selector}
    raw = {"top.data": base["type"]}
    declared = {"top.data": ("logic", ((31, 0),), ())}
    params = ({"top": None}, {"2": ("top", param)})

    def resolve(owner, leaf):
        return "top.data" if owner == "top" and leaf.get("symbol") == "1 data" else None

    return (expr, "logic", 1, "top", resolve, raw, declared, params, None), (expr, base, selector, param)


def test_scalar_localparam_provenance():
    args, _ = fixture()
    result, proofs, cast = field_source(*args)
    assert result["bits_lsb_first"] == [3] and result["signal"] == "top.data"
    assert proofs == [{"instance": "top", "parameter": "K", "value": 3,
                       "method": "direct_typed_literal_localparam"}]
    assert cast is None


@pytest.mark.parametrize("index, change, reason", [
    (0, {"type": "bit"}, "requires_scalar_field_selection"),
    (1, {"symbol": "3 data"}, "unproven_exact_signal_identity_or_type"),
    (1, {"constant": "32'b0"}, "unexpected_runtime_constant_tag"),
    (2, {"symbol": "3 K"}, "unproven_localparam_identity"),
    (2, {"constant": "4"}, "localparam_value_or_tag_disagreement"),
    (3, {"isLocal": False}, "unproven_localparam_identity"),
    (3, {"value": "4"}, "localparam_value_or_tag_disagreement"),
])
def test_scalar_source_refuses_conflicting_evidence(index, change, reason):
    args, nodes = fixture()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        field_source(*args)
