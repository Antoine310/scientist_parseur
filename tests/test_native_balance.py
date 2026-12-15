import pytest
from rtlprep.native_balance import partition


def test_equal_size_substitution():
    with pytest.raises(ValueError):
        partition({("a", 0)}, {("b", 0): "physical"})


def test_disjoint_groups():
    values = {("b", 1): "refused", ("a", 0): "refused", ("a", 1): "physical"}
    result = partition(set(values), values)
    assert result == partition(set(values), dict(reversed(list(values.items()))))
    assert result["statuses"]["refused"]["percent"] == "66.67"
    assert partition(set(), {}) == dict(total=0, statuses={})
