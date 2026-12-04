import pytest

from scripts import oracle_core_load_consumer_pr222 as oracle
from scripts.oracle_core_memory_pr204 import interpret


@pytest.mark.parametrize("kind", ("no_change", "incorrect_response", "incorrect_wb_destination", "incorrect_wb_value"))
def test_wb_consumer_requires_matching_response_and_destination(monkeypatch, kind):
    monkeypatch.setattr(oracle, "verify_transcript", lambda *a, **k: {})
    response = "CPU_LOAD_RESPONSE 16 00000040 00000013"
    consumer = ["CPU_FWD", "16", "00000114", "00718213", "3", "2", "3", "13", "3", "0", "3", "13", "13"]
    if kind == "incorrect_response":
        response = response.replace("00000040", "00000044")
    elif kind == "incorrect_wb_destination":
        consumer[10] = "4"
    elif kind == "incorrect_wb_value":
        consumer[11] = "3"
    log = "\n".join(["CPU_STATE 14 5 5 5", "CPU_STATE 16 5 5 5", "CPU_STATE 17 5 5 5", response,
                     "CPU_FWD 14 00000110 0003a183 7 0 40 40 0 0 0 0 40",
                     " ".join(consumer), "CPU_FWD 17 00000118 0043a223 7 0 40 40 0 0 0 0 40"])
    name = "load_consumer_immediate_next"
    words = oracle.PROGRAMS[name]
    if kind == "no_change":
        assert interpret(words)[0][-1] == ("store", 0x44, 26, 15)
        assert oracle.verify(log, name, words, False)["consumer_raw_a"] == 3
    else:
        with pytest.raises(AssertionError):
            oracle.verify(log, name, words, False)
