import pytest

from scripts.oracle_core_division_pr215 import EXPECTED, PROGRAMS, verify


def test_directed_division_corners_keep_signed_overflow_and_zero_distinct():
    assert EXPECTED["division_overflow_zero"] == (
        (1, 0x80000000), (3, 0), (0, 0xFFFFFFFF), (3, 0x80000000), (2, 0x80000000),
    )
    assert EXPECTED["division_signed_unsigned"][2:] == ((0, 0x55555553), (2, 0), (1, 0xFFFFFFFF))
    with pytest.raises(ValueError, match="unrecognized firmware"):
        verify("", "division_overflow_zero", PROGRAMS["division_signed_unsigned"], False)


def test_division_fixture_has_five_alternating_rv32m_and_signature_instructions():
    for words in PROGRAMS.values():
        assert [word & 127 for word in words[3:-1]] == [0x33, 0x23] * 5
        assert all((word >> 25) == 1 for word in words[3:-1:2])
