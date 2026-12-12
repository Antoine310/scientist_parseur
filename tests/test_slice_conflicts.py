import pytest

from rtlprep.slice_conflicts import intersections, updates


def test_unknown_base_may_alias():
    rows = [{"id": i, "target": name, "status": "unknown"} for i, name in enumerate(("x", "y", None))]
    assert intersections({"items": rows}) == [
        {"sites": [i, 2], "relation": "unknown"} for i in range(2)]
    with pytest.raises(ValueError, match="pair_budget"):
        intersections({"items": rows * 86})


def test_per_bit_last_writer_and_unknown_data():
    steps = [dict(site=i, target="q", bits=bits, guard="a", data=data)
             for i, (bits, data) in enumerate([([2, 1], "x"), ([1, 0], "y")])]
    pins = dict(a=1, x=3, y=2)
    assert updates(steps, pins) == {"q": {2: (1, 0), 1: (0, 1), 0: (1, 1)}}
    assert not updates(steps, dict(pins, a=0))
    with pytest.raises(ValueError, match="invalid_word"):
        updates(steps, dict(pins, y=None))
