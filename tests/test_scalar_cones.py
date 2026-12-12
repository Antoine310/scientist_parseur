import pytest

from rtlprep.scalar_cones import compose, connect, evaluate


def test_composition_and_polarity_mutant():
    drivers = {}
    connect(drivers, "y", "x", True, "site1")
    connect(drivers, "z", "y", True, "site2")
    cone = compose(drivers, {"x"}, "z")
    assert [evaluate(cone, {"x": i}) for i in (0, 1)] == [0, 1]
    drivers["y"]["inverted"] = False
    assert [evaluate(compose(drivers, {"x"}, "z"), {"x": i}) for i in (0, 1)] == [1, 0]
    with pytest.raises(ValueError, match="unavailable_binary"):
        evaluate(cone, {})
    with pytest.raises(ValueError, match="unresolved"):
        compose(drivers, set(), "z")
    with pytest.raises(ValueError, match="multiple_scalar"):
        connect(drivers, "y", "alternate", False, "collision")
    connect(drivers, "x", "z", False, "cycle")
    with pytest.raises(ValueError, match="cycle"):
        compose(drivers, set(), "z")
