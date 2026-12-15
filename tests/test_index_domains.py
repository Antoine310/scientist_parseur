import pytest

from rtlprep.index_domains import domain, selector_values


def test_partial_binary_range():
    assert domain(range(8), (2, 6)) == dict(possible=[2, 3, 4, 5, 6], certain=[], out_of_bounds=[0, 1, 7])
    assert domain([7], (6, 2)) == dict(possible=[], certain=[], out_of_bounds=[7])


@pytest.mark.parametrize("typ", ["logic[8:0]", "logic signed[2:0]", "integer"])
def test_no_truncation_or_free_iteration(typ):
    with pytest.raises(ValueError):
        selector_values(dict(kind="NamedValue", type=typ), "/p", [], lambda _: "i", {"i": typ})
