import sqlite3

import pytest

from scripts import h28a_ledger as ledger
from scripts.rq3_standard import compact, parse_json


def sample(item, **extra):
    n = item["input_tokens"]
    response = dict(object="response", service_tier="default", metadata={"h28_trial": item["slot"]},
                    model="gpt-6.1-terra", id="mock_"+item["slot"], status="completed",
                    reasoning=dict(effort="medium"), max_output_tokens=2048, store=False,
                    tools=[], truncation="disabled",
                    output=[dict(type="message", role="assistant", status="completed",
                                 content=[dict(type="output_text", text="{}")])],
                    usage=dict(input_tokens=n, output_tokens=100, total_tokens=n+100,
                               input_tokens_details=dict(cached_tokens=0),
                               output_tokens_details=dict(reasoning_tokens=10)))
    response.update(extra)
    return compact(response)


def test_pinned_reservation_and_identity():
    plan = ledger.protocol()
    assert len(plan["items"]) == 136 and plan["input_tokens"] == 387460
    assert plan["reservation_nusd"] == 1_780_100_000 < ledger.CAP
    assert max(r["input_tokens"] for r in plan["items"]) == 28259
    rows = [r for r in plan["items"] if r["case"] == "wild0" and r["arm"] in "RF"]
    assert len(rows) == 4 and len({r["sha256"] for r in rows}) == 1
    assert len({r["slot"] for r in rows}) == len({r["request_sha256"] for r in rows}) == 4
    with pytest.raises(ValueError):
        ledger.inspect(rows[1], sample(rows[0]))
    with pytest.raises(ValueError):
        ledger.maximum(dict(input_tokens=32769))


@pytest.mark.parametrize("changes", [dict(model="other"), dict(metadata={}), dict(service_tier="fast"),
                                    dict(store=True), dict(tools=[{}]), dict(previous_response_id="prior"),
                                    dict(reasoning=dict(effort="high")), dict(max_output_tokens=4096),
                                    dict(truncation="auto")])
def test_unexpected_settings(changes):
    item = ledger.protocol()["items"][0]
    with pytest.raises(ValueError):
        ledger.inspect(item, sample(item, **changes))


def test_unexpected_charge():
    item = ledger.protocol()["items"][0]
    for changes in (dict(input_tokens=1, total_tokens=101), dict(total_tokens=5),
                    dict(input_tokens_details=dict(cached_tokens=1)),
                    dict(input_tokens_details=dict(cached_tokens=0, cache_write_tokens=1))):
        data = parse_json(sample(item))
        data["usage"].update(changes)
        with pytest.raises(ValueError):
            ledger.inspect(item, compact(data))


@pytest.fixture
def trial(tmp_path, monkeypatch):
    items = [dict(slot=str(i), input_tokens=100, request_sha256=ledger.sha(bytes([i]))) for i in range(3)]
    monkeypatch.setattr(ledger, "protocol", lambda: dict(items=items))
    monkeypatch.setattr(ledger, "prepare", lambda root: [bytes([i]) for i in range(len(items))])
    return tmp_path/"campaign", items


def test_resume_and_read_only_audit(trial):
    folder, items = trial
    submitted = []

    def send(body):
        submitted.append(body)
        return sample(items[body[0]])

    with pytest.raises(ValueError):
        ledger.run(None, folder, "start", send=send, simulated=False, authorize_nusd=1)
    result = ledger.run(None, folder, "start", send=send, limit=1, simulated=True)
    assert result["pending"] == 2 and result["spent_nusd"] == 600000
    with pytest.raises(ValueError):
        ledger.run(None, folder, "audit", simulated=False)
    assert ledger.run(None, folder, "audit", simulated=True) == result
    assert ledger.run(None, folder, "resume", simulated=True, send=send)["spent_nusd"] == 1800000
    assert ledger.run(None, folder, "resume", simulated=True, send=send)["pending"] == 0
    assert submitted == [bytes([i]) for i in range(3)]
    with sqlite3.connect(folder/"ledger.sqlite") as db:
        db.execute("UPDATE trials SET elapsed=elapsed+1 WHERE pos=1")
    with pytest.raises(ValueError, match="altered"):
        ledger.run(None, folder, "audit", simulated=True)


def test_uncertain_call_is_never_retried(trial):
    folder, items = trial
    calls = []

    def uncertain(body):
        calls.append(body)
        with sqlite3.connect(folder/"ledger.sqlite") as db:
            assert db.execute("SELECT pos,receipt FROM trials").fetchall() == [(0, None)]
        raise TimeoutError()

    with pytest.raises(TimeoutError):
        ledger.run(None, folder, "start", send=uncertain, simulated=True)
    with pytest.raises(ValueError, match="uncertain"):
        ledger.run(None, folder, "resume", send=uncertain, simulated=True)
    assert len(calls) == 1


def test_over_budget_and_crossed_receipts(trial, monkeypatch):
    folder, items = trial
    with monkeypatch.context() as m:
        m.setattr(ledger, "CAP", 30_000_000)
        with pytest.raises(ValueError, match="budget"):
            ledger.run(None, folder.parent/"limit", "start", send=lambda _: pytest.fail(), simulated=True)
    with pytest.raises(ValueError, match="replay"):
        ledger.run(None, folder, "start", send=lambda b: sample(items[b[0]], id="same"), simulated=True)
    with pytest.raises(ValueError, match="replay"):
        ledger.run(None, folder, "resume", send=lambda _: pytest.fail(), simulated=True)
