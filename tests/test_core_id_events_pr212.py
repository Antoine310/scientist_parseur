import pytest

from scripts.oracle_core_id_events_pr212 import EXPECTED_ADMITTED, PROGRAMS, decode_inputs, verify


def test_ecall_is_classified_separately_from_admitted_nop_at_same_pc():
    assert decode_inputs(0x64) == (1, 1, 0, 0, 1, 0, 0)
    assert PROGRAMS["ecall"][4] == 0x73
    assert 0x110 not in EXPECTED_ADMITTED["ecall"]
    assert 0x110 in EXPECTED_ADMITTED["nop_control"]


def test_branch_expected_issue_pc_distinguishes_fallthrough_from_target():
    assert 0x118 not in EXPECTED_ADMITTED["branch_taken"]
    assert 0x118 in EXPECTED_ADMITTED["branch_not_taken"]
    assert 0x11C in EXPECTED_ADMITTED["branch_taken"]
    with pytest.raises(ValueError, match="unrecognized firmware"):
        verify("", "branch_taken", PROGRAMS["branch_not_taken"], False)
