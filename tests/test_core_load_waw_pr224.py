import pytest

from scripts import oracle_core_load_waw_pr224 as oracle
from scripts.oracle_core_memory_pr204 import interpret


@pytest.mark.parametrize("corrupt", (False, True))
def test_waw_observation_requires_rejected_writer_before_load_response(monkeypatch, corrupt):
    monkeypatch.setattr(oracle, "verify_transcript", lambda *a, **k: {})
    log = "\n".join(("CPU_LOAD 15 00000040 00000013 f", "CPU_LOAD_RESPONSE 16 00000040 00000013",
                     "CPU_WAW 15 00000114 00700193 0 1 1 3 1 3 0 0 00000040 00000000",
                     "CPU_WAW 16 00000114 00700193 1 0 1 3 1 3 0 1 00000000 00000013",
                     "CPU_WAW 17 00000118 00718293 1 0 1 5 1 3 1 0 00000007 00000013",
                     "CPU_FWD 16 00000114 00700193 0 0 0 0 0 0 3 13 0",
                     "CPU_FWD 17 00000118 00718293 3 1 13 7 3 7 3 13 7"))
    name = "load_waw_same_next"
    words = oracle.PROGRAMS[name]
    if corrupt:
        log = log.replace("00700193 0 1 1", "00700193 0 0 1")
        with pytest.raises(AssertionError):
            oracle.verify(log, name, words, False)
    else:
        assert oracle.verify(log, name, words, False)["writer_hazard_edges"] == 1
        assert interpret(words)[0][-1] == ("store", 0x44, 14, 15)
