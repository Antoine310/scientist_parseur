import pytest

from scripts.h_preflight import BUDGET, INPUT, Synthetic, execute, service, digest, rehearse

MODEL = "gpt-6.1-terra"
CASES = [(str(i), "toy", dict(text=str(i), id=digest(str(i).encode()))) for i in range(3)]


@pytest.mark.parametrize("model,expected", [("gpt-6.1-terra", 1523712000),
                                             ("gpt-6.2-sol", 3047424000)])
def test_reservations(tmp_path, model, expected):
    result = rehearse(tmp_path/"journal", CASES, model, lambda _: INPUT)
    assert result["trials"] == 3 and result["synthetic"]
    assert result["estimated_nusd"]*128 == expected <= BUDGET[model]


def test_crash_after_count_blocks_replay(tmp_path):
    transport = Synthetic(lambda _: INPUT+1)
    provider = service(MODEL, transport)
    args = tmp_path/"journal", CASES, provider, BUDGET[MODEL]
    with pytest.raises(ValueError, match="preflight bound"):
        execute(*args, "start")
    with pytest.raises(ValueError):
        execute(*args, "resume")
    assert transport.counts == 1 and transport.generations == 0


def test_cap_before_count(tmp_path):
    transport = Synthetic(lambda _: INPUT)
    provider = service(MODEL, transport)
    result = execute(tmp_path/"journal", CASES, provider, provider.tariff.reservation-1, "start")
    assert result["state"] == "budget_stop"
    assert transport.counts == transport.generations == 0
