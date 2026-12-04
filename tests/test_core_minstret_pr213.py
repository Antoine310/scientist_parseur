import pytest

from scripts.oracle_core_minstret_pr213 import PROGRAMS, counter_step, verify


def test_counter_uses_previous_global_inhibition_and_sampled_event():
    assert counter_step(4, inhibit=0, event=1) == 5
    assert counter_step(4, inhibit=1, event=1) == 4
    assert counter_step(4, inhibit=0, event=0) == 4
    assert counter_step(0xFFFFFFFFFFFFFFFF, inhibit=0, event=1) == 0


def test_firmware_differs_only_in_the_clear_mask_of_mcountinhibit():
    enabled, inhibited = PROGRAMS.values()
    assert enabled[1:] == inhibited[1:]
    assert enabled[:2] == (0x00400093, 0x3200B073)
    assert inhibited[0] == 0x00000093
    assert enabled[6] == 0xB0202273
    with pytest.raises(ValueError, match="unrecognized firmware"):
        verify("", "minstret_inhibited", enabled, False)
