import pytest

from scripts.oracle_forwarding_priority_pr223 import expected, replay


def test_forwarding_priority_and_override_are_independent():
    controls = 0b1111110011
    assert expected(controls) == [1, 1, 1]
    assert expected(controls, mutant=True) == [2, 2, 2]
    assert expected(controls | 4) == [1, 0, 1]
    assert expected(controls | 12) == [1, 0, 1]
    assert expected(12) == [1, 0, 0]
    assert expected(8) == [0, 0, 1]


def test_forwarding_log_rejects_order_and_priority_mutations():
    rows = [f"FWD {i} {' '.join(map(str, expected(i)))}" for i in range(1024)]
    assert replay("\n".join(rows))["selector_checks"] == 3072
    rows[727] = "FWD 727 1 0 2"
    with pytest.raises(AssertionError):
        replay("\n".join(rows))
