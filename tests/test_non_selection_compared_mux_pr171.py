import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_compared_mux_candidates import expand


def example():
    def signal(name, typ):
        return {"kind": "NamedValue", "type": typ, "symbol": name}

    word = "logic[1:0]"
    lhs = signal("target", word)
    cond = {"kind": "BinaryOp", "op": "Equality", "type": "logic",
            "left": signal("a", word), "right": signal("b", word)}
    rhs = {"kind": "ConditionalOp", "type": word, "conditions": [{"expr": cond}],
           "left": signal("a", word), "right": signal("c", word)}
    node = {"kind": "Assignment", "type": word, "left": lhs, "right": rhs, "isNonBlocking": False}
    return node, lhs, cond, rhs


def analyze(node, context="continuous"):
    layouts = dict.fromkeys(("target", "a", "b", "c"), "logic[1:0]")
    return expand({"node": node}, {"ast_path": "/node", "context": context},
                  lambda expr: expr["symbol"] if expr["symbol"] in layouts else None,
                  layouts, None, {}, set())


def test_guard_and_branch_may_share_the_same_exact_input():
    result = analyze(example()[0])
    assert result["condition"]["left"]["signal"] == result["when_true"]["signal"] == "a"
    assert result["condition"]["width"] == len(result["coordinates"]) == 2
    assert result["condition_rhs_path"] == "/conditions/0/expr"
    assert result["guard_feasibility"] == "not_proven"


@pytest.mark.parametrize("index, change, reason", [
    (0, {"isNonBlocking": True}, "unsupported_compared_mux_context"),
    (1, {"symbol": "a"}, "compared_mux_target_alias"),
    (2, {"type": "logic[0:0]"}, "unsupported_comparison_expression"),
    (2, {"op": "CaseEquality"}, "unsupported_compared_mux_assignment"),
    (3, {"type": "logic[0:0]"}, "compared_mux_type_disagreement"),
])
def test_refusals(index, change, reason):
    nodes = example()
    nodes[index].update(change)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])
