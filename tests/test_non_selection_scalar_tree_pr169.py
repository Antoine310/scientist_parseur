import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_scalar_tree_candidates import expand


def name(signal):
    return {"kind": "NamedValue", "type": "logic", "symbol": signal}


def binary(op, left, right):
    return {"kind": "BinaryOp", "type": "logic", "op": op, "left": left, "right": right}


def fixture():
    negation = {"kind": "UnaryOp", "type": "logic", "op": "LogicalNot", "operand": name("a")}
    rhs = binary("LogicalAnd", binary("BinaryOr", negation, name("b")), name("a"))
    return {"kind": "Assignment", "type": "logic", "left": name("out"), "right": rhs, "isNonBlocking": True}


def analyze(node, context="AlwaysFF"):
    layouts = dict.fromkeys(("a", "b", "out"), "logic")
    return expand(node, context, lambda e: e["symbol"] if e["symbol"] in layouts else None, layouts)


def test_repeated_leaf_shares_one_input_and_nba_status():
    report = analyze(fixture())
    assert [r["signal"] for r in report["inputs"]] == ["a", "b"]
    assert report["output_by_input_mask"] == "0001"
    assert report["nonblocking"] and report["guard_feasibility"] == "not_proven"
    assert [term["rhs_path"] for term in report["postfix"] if term.get("signal") == "a"] == [
        "/left/left/operand", "/right"]


@pytest.mark.parametrize("part, delta, reason", [
    ("node", {"isNonBlocking": False}, "unsupported_scalar_tree_context"),
    ("node", {"timingControl": {}}, "unsupported_scalar_tree_assignment"),
    ("left", {"symbol": "a"}, "aliased_scalar_tree_target"),
    ("right", {"type": "logic[1:0]"}, "scalar_tree_type_disagreement"),
    ("right", {"constant": "1'b0"}, "constant_tag_outside_dynamic_scope"),
    ("right", {"op": "Add"}, "not_named_scalar_tree"),
])
def test_refusals(part, delta, reason):
    node = fixture()
    {"node": node, **node}[part].update(delta)
    with pytest.raises(Unsupported, match=reason):
        analyze(node)


def test_over_budget_is_a_refusal():
    node = fixture()
    for _ in range(64):
        node["right"] = binary("BinaryAnd", name("a"), node["right"])
    with pytest.raises(Unsupported, match="scalar_tree_node_budget"):
        analyze(node)
