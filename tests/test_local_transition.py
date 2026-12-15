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


def test_isolated_reset_and_clock_boundaries():
    from rtlprep.local_transition import isolated_edge
    from scripts.check_count_edges import PINS, table, boundary
    clk, rst, data, q = PINS
    cond = {"kind": "signal", "path": rst}
    def path(branch, rhs):
        return {"guards": [{"kind": "if", "condition": cond, "branch": branch}],
                "write_count": 1, "writes_in_execution_order": [{"rhs": rhs, "source": {"line": 1}}]}

    item = {"events": [{"signal": clk, "edge": "PosEdge"}, {"signal": rst, "edge": "NegEdge"}],
            "target": q, "paths": [path("then", {"kind": "signal", "path": data}),
                                    path("else", {"kind": "literal", "value": "1'b0"})]}
    bound = item, set(PINS)
    assert len(table(bound)) == 32
    before = boundary([0, 1, 0, 1])
    for after, reason in (({clk: 1, rst: 0}, "one_event"), ({clk: 1, data: 1}, "unstable"),
                          ({clk: 0}, "one_event")):
        with pytest.raises(ValueError, match=reason):
            isolated_edge(bound, before, {**before, **after})
    item["paths"][1]["writes_in_execution_order"][0]["rhs"]["value"] = "1'b1"
    with pytest.raises(AssertionError):
        table(bound)
