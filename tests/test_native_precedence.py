import pytest
from rtlprep.native_precedence import decision


def test_order():
    ops = {1: "=", 2: "="}
    assert decision(1, 2, {}, {(2, 1)}, ops) == ("blocking_order", [2, 1])
    assert decision(1, 2, {}, set(), ops) == ("unknown", [])
    assert decision(1, 2, {}, {(1, 2)}, {1: "<=", 2: "<="}) == ("unknown", [])
    guards = {1: {8: "yes"}, 2: {8: "no"}}
    assert decision(1, 2, guards, set(), ops) == ("opposite_arms", [8])
    with pytest.raises(ValueError):
        decision(1, 2, guards, {(1, 2)}, ops)
