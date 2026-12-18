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


def test_named():
    pytest.importorskip("pyslang")
    from scripts.named_rtl import select_ports

    files = {"m": "mod #(.p(1)) u(\n .ignored(.p(1)),\n .p(f(1,\n 2)),\n .q\n);"}
    excerpt, hits = select_ports(files, [["top.u", "p"]])
    assert hits == [["u", "p", "m", 3, 4]]
    assert len(excerpt["m"]) == 3
    assert select_ports(files, [["top.u", "q"]])[1][0][-2:] == [5, 5]
    assert select_ports(files, [["top.u", "z"]]) == ({}, [])
