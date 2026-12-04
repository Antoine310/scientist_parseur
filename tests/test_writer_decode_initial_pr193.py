import pytest

from rtlprep.writer_decode_initial import label_constraints
from scripts.oracle_writer_decode_initial_pr193 import PROBES, first_line, weights
from scripts.run_writer_decode_initial_pr193 import verify_observations


def test_each_dispatch_arm_checks_all_labels_and_default_checks_all_false():
    a, b = {"ast_path": "/a"}, {"ast_path": "/b"}
    assert label_constraints([a, b], 1) == [(a, 0), (b, 1)]
    assert label_constraints([a, b], -1) == [(a, 0), (b, 0)]


def test_illegal_route_does_not_consult_earlier_dispatch_labels():
    # jump and ebreak labels both true, but the case is bypassed.
    bits = [0] * 14
    bits[0] = bits[1] = bits[10] = 1
    assert first_line(bits, 0, 0) == 535
    bits[10] = 0
    assert first_line(bits, 0, 0) is None
    assert len(weights()) == 18


def test_pinned_observation_detects_wrong_illegal_flag():
    rows = ["DECODE_INITIAL " + " ".join(map(str, r)) for r in PROBES]
    assert verify_observations("\n".join(rows))["illegal_flag_checks"] == 12
    rows[0] = rows[0][:-1] + "0"
    with pytest.raises(AssertionError):
        verify_observations("\n".join(rows))
