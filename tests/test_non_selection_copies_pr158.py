import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_copy_candidates import expand


TYPE = "logic signed[11:4]"


def fixture():
    left = {"kind": "NamedValue", "symbol": "1 output", "type": TYPE}
    right = {"kind": "NamedValue", "symbol": "2 input", "type": TYPE}
    node = {"kind": "Assignment", "type": TYPE, "left": left, "right": right, "isNonBlocking": False}
    return node, left, right


def analyze(node, context="AlwaysComb"):
    names = {"1 output": "top.output", "2 input": "top.input"}
    return expand(node, context, lambda e: names.get(e["symbol"]), dict.fromkeys(names.values(), TYPE))


def test_copy_preserves_declared_indices_and_signedness():
    result = analyze(fixture()[0])
    assert result["source"]["signal"] == "top.input"
    assert result["target"]["signal"] == "top.output"
    assert result["source"]["type"] == result["target"]["type"] == TYPE
    assert result["position_pairs"] == [{"source_bit": k, "target_bit": k} for k in range(4, 12)]
    assert result["functional_influence"] == "not_proven"


def test_nba_reports_positions_at_evaluation():
    node, *_ = fixture()
    node["isNonBlocking"] = True
    r = analyze(node, "AlwaysFF")
    assert r["nonblocking"] and r["guard_feasibility"] == "not_proven"
    with pytest.raises(Unsupported, match="unsupported_copy_context"):
        analyze(node, "continuous")


@pytest.mark.parametrize("index, changes, reason", [
    (0, {"op": "Add"}, "unsupported_copy_assignment"),
    (0, {"timingControl": {"kind": "Delay"}}, "unsupported_copy_assignment"),
    (1, {"kind": "MemberAccess"}, "not_named_copy_target"),
    (1, {"symbol": "9 output"}, "unproven_exact_signal_identity_or_type"),
    (2, {"symbol": "9 input"}, "unproven_exact_signal_identity_or_type"),
    (2, {"type": "logic[11:4]"}, "copy_type_disagreement"),
    (2, {"kind": "Conversion"}, "not_direct_named_copy"),
    (2, {"constant": "8'd0"}, "constant_tag_outside_dynamic_scope"),
])
def test_copy_refuses_unproven_evidence(index, changes, reason):
    nodes = fixture()
    nodes[index].update(changes)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])


def test_equal_enum_spelling_requires_a_distinct_contract():
    nodes = fixture()
    for node in nodes:
        node["type"] = "249 pkg::state_t"
    with pytest.raises(Unsupported, match="not_packed_integral_copy"):
        analyze(nodes[0])
