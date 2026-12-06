import pytest

from scripts.oracle_core_counter_memory_pr242 import verify_counter_transition


def test_counter_increment_has_to_match_the_registered_id_event():
    previous = [22, 0, 0, 0, 7, 7]
    current = [23, 0, 0, 1, 7, 8]
    instruction = [22, 0x120, 0x0033A183, 0x60, 0x30]
    verify_counter_transition(previous, current, instruction)
    with pytest.raises(AssertionError):
        verify_counter_transition(previous, current, instruction[:-1] + [0x10])
