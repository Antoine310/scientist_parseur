import pytest

from scripts.port_factor import sample


@pytest.mark.parametrize("n", [2, 8, 32, 128])
def test_controlled_difference(n):
    left, right = (sample(n, flag)["records"] for flag in (True, False))
    assert len({r["signal"] for r in right}) == n
    for a, b in zip(left, right, strict=True):
        assert a["signal"] == "s000"
        assert len(b["signal"]) == len(a["signal"])
        assert dict(b, signal="s000") == a
