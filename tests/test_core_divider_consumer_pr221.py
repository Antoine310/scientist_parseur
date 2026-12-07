import pytest

from scripts import oracle_core_divider_consumer_pr221 as oracle


@pytest.mark.parametrize("kind", ("no_change", "incorrect_selector", "stale_operand", "wrong_destination"))
def test_transfer_requires_matching_ex_forwarded_value(monkeypatch, kind):
    monkeypatch.setattr(oracle, "verify_response", lambda *_: {
        "divider_packet": {"start_cycle": 15, "transfer_cycle": 47, "backpressure_cycles": 0},
        "signature_store_grant": 49,
    })
    consumer = ["CPU_FWD", "47", "00000114", "00718213", "3", "1", "3", "6", "3", "6", "0", "0", "6"]
    if kind == "incorrect_selector":
        consumer[5] = "0"
    elif kind == "stale_operand":
        consumer[-1] = "3"
    elif kind == "wrong_destination":
        consumer[8] = "4"
    log = "\n".join(["CPU_STATE 14 5 5 5", "CPU_STATE 47 5 5 5", "CPU_STATE 48 5 5 5",
                     "CPU_FWD 14 00000110 0220c1b3 1 0 13 13 0 0 0 0 13",
                     " ".join(consumer), "CPU_FWD 48 00000118 0043a223 7 0 40 40 0 0 0 0 40"])
    name = "divider_consumer_immediate_next"
    if kind == "no_change":
        assert oracle.verify(log, name, oracle.PROGRAMS[name], False)["consumer_raw_a"] == 3
    else:
        with pytest.raises(AssertionError):
            oracle.verify(log, name, oracle.PROGRAMS[name], False)
