import pytest
from rtlprep.native_context import paths, lexical, locations


def test_shadowing_and_feedback():
    rows = {0: dict(lhs=["a"], rhs=["c"]), 1: dict(lhs=["a"], rhs=["x"]),
            2: dict(lhs=["b"], rhs=["a", "+", "a"]), 3: dict(lhs=["c"], rhs=["b"]),
            4: dict(lhs=["a", "[", "0", "]"], rhs=["q"])}
    assert paths(lexical(rows))[3] == {(0, 2, 3), (1, 2, 3)}
    assert paths([[1, 2], [2, 3], [3, 2], [2, 2]]) == {3: {(1, 2, 3)}}


def test_lines():
    span = [[3, 5, 1], [3, 6, 8]]
    assert locations([span, span, [[3, 6, 2], [3, 6, 3]]]) == ((3, 5), (3, 6))
    with pytest.raises(ValueError):
        locations([[[0, 1, 1], [1, 2, 2]]])


def test_scope_partition():
    from rtlprep.native_context import predicates
    span = [[0, 1, 1], [0, 1, 4]]
    block = dict(guards=[], disagreements=[[2, [], [[1, "no"]]]])
    branches = [dict(slot=1, status="matched", no=span, predicate=span)]
    with pytest.raises(ValueError):
        predicates(block, [], branches)
    row = dict(slot=2, status="resolved", links=[[1, "no"]])
    assert predicates(block, [row], branches) == {2: [span]}
    with pytest.raises(ValueError):
        predicates(block, [dict(row, links=[])], branches)
