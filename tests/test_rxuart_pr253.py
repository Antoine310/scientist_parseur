import pytest

from scripts.oracle_rxuart_pr253 import BAUDS, audit, encode_8n1, plan


def test_wire_is_lsb_first_and_has_separate_bad_stop():
    assert encode_8n1(0x96) == [0, 0, 1, 1, 0, 1, 0, 0, 1, 1]
    assert encode_8n1(0x96, stop=0)[-1] == 0
    for baud in BAUDS:
        wire, windows = plan(baud)
        lo, hi = windows["invalid_stop"]
        assert [rx for _, rx in wire[lo:hi:baud]] == encode_8n1(0x5A, stop=0) + [1]*20
        break_lo, break_hi = windows["break"]
        assert wire[break_lo:break_hi] == [(0, 0)] * (20 * baud)
        with pytest.raises(AssertionError):
            audit("", baud)
