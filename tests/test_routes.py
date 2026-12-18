import pytest

from rtlprep.port_query import restrict
from scripts.port_factor import sample


def test_exact_refusal():
    doc = sample(2, True)
    row = doc["records"][1]
    row.update(signal=None, refusal="expression")
    assert restrict(doc, [["top.u", "p001"]])["records"] == [row]


@pytest.mark.parametrize("targets", [[], [["u", "p000"]], [["top.u", "p001"]]*2,
                                     [["top.u", "p"]], ["ab"]])
def test_bad_query(targets):
    with pytest.raises(ValueError):
        restrict(sample(2, True), targets)
