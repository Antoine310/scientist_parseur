import pytest

from scripts.oracle_lsu_byte_lanes_pr233 import expected_mask, witness


@pytest.mark.parametrize(("size", "address", "first", "second"), (
    (0, 0x41, 14, 1), (0, 0x42, 12, 3), (0, 0x43, 8, 7),
    (1, 0x41, 6, 0), (1, 0x43, 8, 1), (2, 0x43, 8, 0), (3, 0x43, 8, 0),
))
def test_footprint_masks(size, address, first, second):
    assert expected_mask(address, size, False) == first
    assert expected_mask(address, size, True) == second


def test_witness_requires_real_second_beat():
    log = "\n".join(("SAT proof finished - model found: FAIL!", r"\base 67 43 1000011",
                     r"\displacement 0 0 0000000", r"\control 5 5 00000101", r"\observed_mask 1 1 0001"))
    assert witness(log)["mutant_first"] == 8
    with pytest.raises(AssertionError):
        witness(log.replace("00000101", "00000001"))
