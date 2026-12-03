import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_enum_candidates import expand
from rtlprep.typed_layout import Types


def example():
    enum_type = "10 codes::state_t"
    alias = {"kind": "TypeAlias", "addr": 11, "name": "state_t", "target": enum_type}
    member = {"kind": "EnumValue", "addr": 12, "name": "IDLE", "value": "2'b0"}
    definition = {"kind": "EnumType", "addr": 10, "name": "state_t",
                  "baseType": "logic[1:0]", "members": [member]}
    port_type = "11 codes::state_t"
    lhs = {"kind": "NamedValue", "type": port_type, "symbol": "2 state"}
    rhs = {"kind": "NamedValue", "type": enum_type, "symbol": "12 IDLE"}
    node = {"kind": "Assignment", "type": port_type, "left": lhs, "right": rhs, "isNonBlocking": True}
    ast = {"design": {"members": [{"kind": "Package", "name": "codes", "members": [definition, alias]}, node]}}
    return ast, node, lhs, rhs, member


def analyze(ast, context="AlwaysFF"):
    return expand(ast, {"ast_path": "/design/members/1", "context": context},
                  lambda expr: "top.state" if expr["symbol"] == "2 state" else None,
                  {"top.state": "11 codes::state_t"}, Types(ast))


def test_alias_and_definition_resolve_to_one_member():
    ast, *_ = example()
    result = analyze(ast)
    assert result["enum_member_ast_path"] == "/design/members/0/members/0/members/0"
    assert result["target"] == {"signal": "top.state", "enum_type": "codes::state_t",
                                "base_type": "logic[1:0]", "bits_lsb_first": [0, 1]}
    assert result["values_lsb_first"] == ["0", "0"]
    assert result["nonblocking"] and result["guard_feasibility"] == "not_proven"


@pytest.mark.parametrize("index, change, reason", [
    (1, {"op": "Add"}, "unsupported_enum_assignment"),
    (2, {"symbol": "3 state"}, "unproven_enum_target"),
    (3, {"type": "11 other::state_t"}, "enum_result_identity_disagreement"),
    (3, {"symbol": "19 IDLE"}, "unproven_enum_member"),
    (3, {"symbol": "2 state"}, "unproven_enum_member"),
    (3, {"constant": "2'b1"}, "enum_folded_disagreement"),
    (4, {"value": "2'b1"}, "enum_declaration_value_disagreement"),
])
def test_mismatched_declarations_and_expressions_are_refused(index, change, reason):
    nodes = example()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])


def test_nonblocking_continuous_receipt_is_refused():
    with pytest.raises(Unsupported, match="unsupported_enum_assignment_context"):
        analyze(example()[0], "continuous")
