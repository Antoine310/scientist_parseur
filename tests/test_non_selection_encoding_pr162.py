import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_enum_encodings import expand
from rtlprep.typed_layout import Types


def example():
    enum_type = "10 codes::state_t"
    member = {"kind": "EnumValue", "addr": 12, "name": "IDLE", "value": "2'b0"}
    definition = {"kind": "EnumType", "addr": 10, "name": "state_t",
                  "baseType": "logic[1:0]", "members": [member]}
    port_type = "logic[1:0]"
    lhs = {"kind": "NamedValue", "type": port_type, "symbol": "2 state"}
    leaf = {"kind": "NamedValue", "type": enum_type, "symbol": "12 IDLE"}
    rhs = {"kind": "Conversion", "type": port_type, "operand": leaf}
    node = {"kind": "Assignment", "type": port_type, "left": lhs, "right": rhs, "isNonBlocking": False}
    ast = {"design": {"members": [{"kind": "Package", "name": "codes", "members": [definition]}, node]}}
    return ast, node, lhs, rhs, leaf


def analyze(ast, typ="logic[1:0]"):
    return expand(ast, {"ast_path": "/design/members/1", "context": "AlwaysComb"},
                  lambda expr: "top.state" if expr["symbol"] == "2 state" else None,
                  {"top.state": typ}, Types(ast))


def test_same_width_encoding_reports_member_and_coordinates():
    result = analyze(example()[0])
    assert result["enum_member_ast_path"] == "/design/members/0/members/0/members/0"
    assert result["values_lsb_first"] == [0, 0]
    assert result["target"]["bits_lsb_first"] == [0, 1]
    assert result["model_domain"] == "defined_binary_inputs_only"


@pytest.mark.parametrize("index, change, reason", [
    (1, {"isNonBlocking": True}, "not_plain_blocking_assignment"),
    (2, {"kind": "MemberAccess"}, "not_named_enum_encoding_target"),
    (3, {"constant": "2'b1"}, "enum_folded_disagreement"),
    (4, {"symbol": "21 IDLE"}, "unproven_enum_value_identity"),
    (4, {"type": "logic[1:0]"}, "not_package_enum_source"),
])
def test_unsupported_declarations_and_expressions(index, change, reason):
    nodes = example()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])


def test_widening_remains_outside_contract():
    ast, node, lhs, rhs, _ = example()
    for expr in (node, lhs, rhs):
        expr["type"] = "logic[2:0]"
    with pytest.raises(Unsupported, match="enum_result_layout_disagreement"):
        analyze(ast, typ="logic[2:0]")
