import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_literal_candidates import decode, expand


def fixture():
    left = {"kind": "NamedValue", "symbol": "1 target", "type": "logic[7:0]"}
    leaf = {"kind": "IntegerLiteral", "type": "bit[7:0]", "value": "8'b10000101"}
    right = {"kind": "Conversion", "type": left["type"], "operand": leaf}
    node = {"kind": "Assignment", "type": left["type"], "left": left, "right": right, "isNonBlocking": False}
    return node, left, right, leaf


def analyze(node, context="AlwaysComb"):
    return expand(node, context, lambda e: "top.target" if e["symbol"] == "1 target" else None,
                  {"top.target": "logic[7:0]"})


def test_local_binary_values_and_explicit_coordinates():
    result = analyze(fixture()[0])
    assert result["values_lsb_first"] == list("10100001")
    assert result["target"]["bits_lsb_first"] == list(range(8))
    assert result["target"]["signal"] == "top.target"
    assert result["permanent_constant"] == "not_inferred"


def test_nba_reports_expression_value_without_inferring_a_transition():
    node, *_ = fixture()
    node["isNonBlocking"] = True
    result = analyze(node, "AlwaysFF")
    assert result["nonblocking"] is True
    assert result["observation"] == "rhs_value_at_assignment_evaluation"
    assert result["guard_feasibility"] == "not_proven"
    with pytest.raises(Unsupported, match="unsupported_literal_context"):
        analyze(node, "continuous")


def test_slang_wide_hexadecimal_and_octal_serializations():
    assert decode("64'h8000000000000001", 64, "bit") == ["1", *(["0"] * 62), "1"]
    assert decode("8'o201", 8, "bit") == list("10000001")


@pytest.mark.parametrize("index, changes, reason", [
    (0, {"op": "Add"}, "unsupported_literal_assignment"),
    (0, {"timingControl": {"kind": "Delay"}}, "unsupported_literal_assignment"),
    (1, {"kind": "MemberAccess"}, "not_named_literal_target"),
    (1, {"symbol": "2 target"}, "unproven_exact_signal_identity_or_type"),
    (1, {"type": "logic[6:0]"}, "unsupported_literal_assignment"),
    (2, {"constant": "8'd132"}, "state_literal_tag_disagreement"),
    (3, {"type": "bit[6:0]"}, "literal_conversion_width_disagreement"),
    (3, {"type": "logic[7:0]"}, "not_unsigned_bit_to_logic"),
    (3, {"kind": "UnbasedUnsizedIntegerLiteral"}, "not_direct_literal_conversion"),
    (3, {"value": "8'b1000010x"}, "unknown_in_two_state_literal"),
    (3, {"value": "8'd256"}, "state_literal_overflow"),
    (3, {"value": "7'd1"}, "unproven_state_literal"),
])
def test_refuses_unproven_shape_and_value(index, changes, reason):
    nodes = fixture()
    nodes[index].update(changes)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])
