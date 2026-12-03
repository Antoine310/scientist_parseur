import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_equality_candidates import comparison


def fixture():
    left = {"kind": "NamedValue", "type": "logic[2:0]", "symbol": "a"}
    right = {"kind": "NamedValue", "type": "logic[2:0]", "symbol": "b"}
    expr = {"kind": "BinaryOp", "op": "Equality", "type": "logic", "left": left, "right": right}
    return expr, left, right


def analyze(expr):
    layouts = dict.fromkeys(("a", "b"), "logic[2:0]")
    return comparison({}, "", expr, lambda e: e["symbol"] if e["symbol"] in layouts else None,
                      layouts, None, {}, set())


@pytest.mark.parametrize("op, reduction", [("Equality", "all_pairs_equal"), ("Inequality", "any_pair_differs")])
def test_equality_uses_declared_word_positions(op, reduction):
    expr, _, _ = fixture()
    expr["op"] = op
    result = analyze(expr)
    assert result["width"] == 3 and result["reduction"] == reduction
    assert result["coordinates"][-1] == {"left_position": 2, "right_position": 2}


@pytest.mark.parametrize("part, delta, reason", [
    (0, {"op": "CaseEquality"}, "unsupported_comparison_expression"),
    (0, {"constant": "1'b1"}, "unsupported_comparison_expression"),
    (2, {"type": "logic[1:0]"}, "comparison_operand_type_disagreement"),
    (2, {"symbol": "a"}, "comparison_requires_distinct_runtime_inputs"),
    (2, {"symbol": "77 missing"}, "unproven_comparison_package_constant"),
])
def test_refusals(part, delta, reason):
    nodes = fixture()
    nodes[part].update(delta)
    with pytest.raises(Unsupported, match=reason):
        analyze(nodes[0])
