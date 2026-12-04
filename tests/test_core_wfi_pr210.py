import pytest

from scripts.oracle_core_wfi_pr210 import PROGRAMS, verify


def test_firmware_differs_in_the_local_enable_setup_only():
    enabled, masked = PROGRAMS.values()
    assert enabled[3:] == masked[3:]
    assert enabled[3] == 0x30409073  # csrw mie,x1
    assert enabled[6] == 0x10500073  # wfi
    assert enabled[1:3] == (0x000010B7, 0x80008093)
    assert masked[1:3] == (0x00000093, 0x00000013)


def test_profile_oracle_refuses_an_image_with_the_opposite_local_mask():
    with pytest.raises(ValueError, match="unrecognized firmware"):
        verify("", PROGRAMS["wfi_local_enabled"], False, True)
