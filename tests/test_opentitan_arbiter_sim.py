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


@pytest.mark.parametrize("n", [3, 5, 8])
def test_ppc_reference_retains_a_blocked_selection_and_wraps(n):
    from scripts.oracle_opentitan_ppc_sim import choices, vectors

    result = list(choices(vectors(n), n))
    assert result[:5] == [None, None, n - 1, n - 1, n - 1]
    assert result[5:5 + n + 2] == [*range(n), 0, 1]
    assert result[-6:] == [None, n - 1, 0, 0, n - 1, None]
