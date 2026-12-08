import pytest

from scripts.oracle_priority_encoder_pr252 import audit_vectors, selection


def test_extremal_selection_and_invalid_payload_scope():
    assert selection(0b10100, True) == 2 and selection(0b10100, False) == 4
    assert selection(0, True) is None
    log = "VECTOR 0 0 3 0\nVECTOR 1 1 0 1\nVECTOR 2 1 1 2\nVECTOR 3 1 0 1\n"
    assert audit_vectors(log, 2, True) == {"vectors": 4, "valid_vectors": 3, "invalid_sample": [0, 3, 0]}
    with pytest.raises(AssertionError):
        audit_vectors(log, 2, False)
    with pytest.raises(AssertionError):
        audit_vectors(log.removeprefix("VECTOR 0 0 3 0\n"), 2, True)
