import pytest

from scripts import oracle_core_branch_store_pr227 as oracle
from scripts.oracle_core_memory_pr204 import interpret


@pytest.mark.parametrize("unauthorized_request", (False, True))
def test_taken_path_rejects_even_ungranted_side_store(monkeypatch, unauthorized_request):
    monkeypatch.setattr(oracle, "verify_branch", lambda *a, **k: {
        "branch_reference": {"taken": True}, "store_signature": [[0x44, 26, 15]],
    })
    words = oracle.PROGRAMS["branch_store_taken_next"]
    assert ("store", 0x48, 19, 15) not in interpret(words)[0]
    log = "CPU_DATA_WAIT 20 00000048 00000013 f" if unauthorized_request else ""
    if unauthorized_request:
        with pytest.raises(AssertionError):
            oracle.verify(log, "branch_store_taken_next", words, False)
    else:
        assert oracle.verify(log, "branch_store_taken_next", words, False)["side_store_response"] is None
