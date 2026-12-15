import pytest
from rtlprep.native_crossings import join


def test_multiple_candidates():
    chains = {"p": dict(targets=[[3, 5], [4, 5]], reads=[[8, [6]]]),
              "c": dict(targets=[[9, 6]], reads=[[7, [5]]])}
    ports = [dict(instance="c", parent="p", direction="In", slot=1),
             dict(instance="c", parent="p", direction="Out", slot=2),
             dict(instance="c", parent="p", direction="In", slot=3, refusal="selection")]
    bound = {("c", 1): (5, 5), ("c", 2): (6, 6)}
    rows, counts = join(ports, bound, chains)
    assert rows[0]["writers"] == [3, 4] and rows[0]["readers"] == [7]
    assert rows[1]["writers"] == [9] and rows[1]["readers"] == [8]
    assert counts["pairs"] == 3 and rows[2]["status"] == "excluded"
    with pytest.raises(ValueError):
        join(ports, {}, chains)
