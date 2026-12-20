import pytest

from scripts.h28_chains import CUTS, check_rows, profile


def test_seven_chain_instances_and_two_cuts():
    bus, memory = profile("cv32e40p"), profile("cva6-rv64")
    assert len(bus) == 2 and len(memory) == 5
    for name in CUTS:
        assert memory[name][-1]["NumWords"] == 256
        assert memory[name+".i_tc_sram"][-1]["DataWidth"] == 64
    with pytest.raises(ValueError):
        profile("other")


@pytest.mark.parametrize("stem, rows", [
    ("cv32e40p", ["ROW 00 e 22334411 00001001 1 0", "ROW 01 e 22334411 00001001 1 1",
                  "ROW 10 1 22334411 00001000 1 0", "ROW 11 1 22334411 00001000 1 1"]),
    ("cva6-rv64", ["ROW 0000 88 88 88 00", "ROW 0001 88 88 88 ab",
                   "ROW 0100 88 88 ff 00", "ROW 0101 88 88 ff ab"]),
])
def test_full_trace_required(stem, rows):
    check_rows(stem, rows)
    for bad in (rows[::-1], rows[:-1], rows+rows[:1], rows[:3]+[rows[-1][:-1]+"x"]):
        with pytest.raises(ValueError):
            check_rows(stem, bad)
