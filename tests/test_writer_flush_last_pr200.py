import pytest

from scripts.oracle_writer_last_flush_pr200 import expected_sequence, verify_observations
from scripts.oracle_writer_nested_case_pr189 import physical_observations


def test_multiple_true_labels_only_refused_if_dispatch_is_evaluated():
    assert expected_sequence(3, 0) is None
    assert expected_sequence(3, 1) == ((285, 9), (1022, 5))
    assert expected_sequence(3, 2) == ((285, 9), (1022, 5))
    assert expected_sequence(3, 4 | 16) == ((285, 9), (1022, 5), (1052, 12))


def test_equal_final_states_can_have_distinct_last_writers():
    assert expected_sequence(4, 0)[-1] == (1078, 10)
    assert expected_sequence(8, 0)[-1] == (1082, 10)
    assert expected_sequence(16, 0)[-1] == (1086, 10)


def test_rtl_value_match_requires_complete_original_stimulus_population():
    rows = list(physical_observations())
    assert verify_observations(rows)["stimuli"] == 576
    with pytest.raises(AssertionError):
        verify_observations(rows[:-1] + [rows[0]])
    wrong = list(rows[-1])
    wrong[3] = 0
    with pytest.raises(AssertionError):
        verify_observations(rows[:-1] + [wrong])
