import pytest

from scripts.oracle_opentitan_filter import negative_control, samples, verify


def test_bypass_still_trains_filter_and_reset_clears_value():
    drive = [(0, 1, 0), *([(1, 0, 1)] * 3), *([(1, 1, 0)] * 3), (0, 1, 1)]
    assert list(samples(drive, 3)) == [
        (0, 0), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 0), (0, 0),
    ]


def test_trace_rejects_bad_sample_and_wrong_vector_association():
    drive = [(0, 0, 1), (1, 0, 0)]
    log = "FILTER 0 0 0 1 1 1\nFILTER 1 1 0 0 0 0\nFILTER_DONE 2\n"
    assert verify(log, drive, 2)["observations"] == 4
    assert negative_control(log, drive, 2) == "incorrect_output_refused"
    with pytest.raises(ValueError, match="input association"):
        verify(log.replace("1 1 0 0", "1 1 1 0"), drive, 2)
    with pytest.raises(ValueError, match="trace population"):
        verify(log.replace("FILTER_DONE 2", "FILTER_DONE 3"), drive, 2)
