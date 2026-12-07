import pytest

from scripts.oracle_core_divider_backpressure_pr218 import PROGRAMS, WAIT, WORDS, verify


def test_response_latency_contrast_reuses_identical_firmware():
    assert set(PROGRAMS.values()) == {WORDS}
    assert set(WAIT.values()) == {1, 64}
    assert WORDS[3] & 127 == WORDS[5] & 127 == 0x23
    assert WORDS[4] >> 25 == 1


def test_oracle_rejects_changed_divide_word():
    with pytest.raises(ValueError, match="unrecognized firmware"):
        verify("", "divider_response_next", WORDS[:4] + (0x13,) + WORDS[5:], False)
