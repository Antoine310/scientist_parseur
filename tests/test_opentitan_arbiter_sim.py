import pytest

from scripts.oracle_opentitan_arbiter_sim import fixed_choices, negative_control, verify

TRACE = """ARB 0 0 0 0 030201 0 0 2 ff
ARB 1 1 6 0 030201 1 0 1 02
ARB 2 1 6 1 030201 1 2 1 02
ARB_DONE 3
"""
VECTORS = [(0, 0, 0, 0x030201), (1, 6, 0, 0x030201), (1, 6, 1, 0x030201)]


def test_fixed_arbiter_distinguishes_validity_and_grant():
    result = verify(TRACE, VECTORS, 3)
    assert (result["qualified_selections"], result["blocked_valid"], result["grants"]) == (2, 1, 1)
    assert negative_control(TRACE, VECTORS, 3, fixed_choices) == "incorrect_grant_refused"


def test_invalid_payload_only_qualifies_when_valid():
    with pytest.raises(ValueError, match="selected index or payload"):
        verify(TRACE.replace("1 2 1 02", "1 2 1 03"), VECTORS, 3)
