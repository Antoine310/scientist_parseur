import pytest
from rtlprep.native_compact import compact, expand


@pytest.mark.parametrize("words", [[], [""], ['"two words"'], ["a", "<<", "b"], ["\t", "x"]])
def test_round_trip(words):
    source = dict(files={"2": "f"}, checksums={"f": "hash"},
                  items=[dict(lhs=["x"], rhs=words), dict(status="refused", reason="unknown")])
    page = compact(source)
    assert source["items"][0]["lhs"] == ["x"]
    assert page["items"][0]["lhs"] == "x"
    assert expand(page) == source


def test_reject_loss():
    with pytest.raises(ValueError):
        compact(dict(files={}, checksums={"f": "hash"}, items=[]))
    with pytest.raises(ValueError):
        expand(dict(files={}, items=[dict(lhs="a  b")]))
