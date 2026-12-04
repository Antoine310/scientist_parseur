import pytest

from scripts import oracle_core_divider_register_pr219 as oracle
from scripts.oracle_core_divider_backpressure_pr218 import WORDS


@pytest.mark.parametrize("corruption", ("none", "destination", "value", "missing_edge", "premature_accept"))
def test_register_observation_requires_identity_value_and_edge(monkeypatch, corruption):
    monkeypatch.setattr(oracle, "verify_bus", lambda *_: {
        "divider_packet": {"start_cycle": 8, "transfer_cycle": 10, "result": 6, "backpressure_cycles": 1},
        "samples": [[8, 0, 1, 1, 1, 0, 0, 3], [9, 2, 2, 1, 1, 1, 0, 6], [10, 2, 0, 1, 1, 1, 1, 6]],
        "signature_store_grant": 11,
    })
    write = ["CPU_DIV_RF 8 0 0 00000000 1 3 00000003 0 0 00000000 00000003",
             "CPU_DIV_RF 9 0 0 00000000 1 3 00000006 0 0 00000003 00000006",
             "CPU_DIV_RF 10 0 0 00000000 1 3 00000006 1 1 00000006 00000006"]
    if corruption == "destination":
        write[0] = write[0].replace("1 3 00000003", "1 4 00000003")
    elif corruption == "value":
        write[1] = write[1].removesuffix("6") + "7"
    elif corruption == "missing_edge":
        del write[1]
    elif corruption == "premature_accept":
        write[0] = write[0].replace("00000003 0 0", "00000003 1 1")
    log = "\n".join(["CPU_DIV_ID 7 00000110 0220c1b3 3", "CPU_DIV_ID 10 00000114 0033a223 4",
                     *(f"CPU_STATE {cycle} 5 5 5" for cycle in range(7, 11)),
                     "CPU_DIV_RF 7 0 0 00000000 0 0 00000000 1 1 00000000 00000000", *write])
    if corruption == "none":
        evidence = oracle.verify(log, "divider_response_delayed", WORDS, False)
        assert evidence["first_x3_result_cycle"] == 9
        assert evidence["x3_port_b_writes_before_transfer"] == 2
    else:
        with pytest.raises(AssertionError):
            oracle.verify(log, "divider_response_delayed", WORDS, False)
