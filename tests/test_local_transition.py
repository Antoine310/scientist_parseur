import pytest

from rtlprep.local_transition import predicate


def test_compound_truth_and_polarity_mutant():
    a, b = [dict(kind="signal", path=k) for k in "ab"]
    expr = dict(kind="binary", operator="LogicalAnd", left=a,
                right=dict(kind="unary", operator="LogicalNot", operand=b))
    inputs = [dict(a=n//2, b=n%2) for n in range(4)]
    assert [predicate(expr, v, set("ab")) for v in inputs] == [0, 0, 1, 0]
    assert [predicate(dict(expr, right=b), v, set("ab")) for v in inputs] == [0, 0, 0, 1]
    with pytest.raises(ValueError, match="unavailable_binary"):
        predicate(expr, {"a": 0}, set("ab"))
    with pytest.raises(ValueError, match="unsupported_binary"):
        predicate(dict(expr, operator="Add"), inputs[0], set("ab"))


def test_nested_negation_budget():
    node = dict(kind="signal", path="a")
    for _ in range(9):
        node = dict(kind="unary", operator="LogicalNot", operand=node)
    with pytest.raises(ValueError, match="depth"):
        predicate(node, {"a": 0}, {"a"})
