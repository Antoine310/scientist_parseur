import pytest

from scripts import oracle_core_load_register_pr225 as oracle


@pytest.mark.parametrize("corrupt", (False, True))
def test_register_observation_requires_wb_data_and_complete_edges(monkeypatch, corrupt):
    monkeypatch.setattr(oracle, "verify_waw", lambda *_: {
        "load_response_cycle": 3, "writer_admission_cycle": 2,
        "operand_samples": [[3, 0x118, 0x00718293, 3, 2, 3]],
    })
    log = "\n".join(("CPU_STATE 1 5 5 5", "CPU_STATE 2 5 5 5", "CPU_STATE 3 5 5 5",
                     "CPU_DIV_ID 3 00000118 00718293 5",
                     "CPU_DIV_RF 1 0 0 0 1 3 3 1 1 0 3",
                     "CPU_DIV_RF 2 0 0 0 0 4 0 1 1 3 3",
                     "CPU_DIV_RF 3 1 3 13 0 4 0 1 1 3 13"))
    name = "load_waw_other_next"
    words = oracle.PROGRAMS[name]
    if corrupt:
        log = log.replace("3 1 3 13", "3 1 3 12")
        with pytest.raises(AssertionError):
            oracle.verify(log, name, words, False)
    else:
        assert oracle.verify(log, name, words, False)["port_a_x3_writes"] == [[3, 19, 3, 19, 1, 1]]
