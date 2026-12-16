from dataclasses import replace
import json
import sqlite3

import pytest

from scripts.audit_rq3_api import evaluate, summarize
from scripts.rq3_api import execute, plan
from scripts.rq3_responses import Fixture, decode, request
from scripts.run_rq3_dry import digest


class Spy(Fixture):
    def __init__(self):
        self.calls = []

    def send(self, body):
        self.calls.append(body)
        return super().send(body)


def trials():
    return [(f"fixture-{i}", "ABC"[i % 3], dict(text=str(i), id=digest(str(i).encode())))
            for i in range(48)]


def response():
    f = Fixture()
    return json.loads(f.send(f.prepare("one")))


def parse(obj):
    return decode(json.dumps(obj).encode(), Fixture.model, Fixture.tariff)


def test_quote_and_wire():
    service = Spy()
    estimate, bodies = plan(trials(), service, 0)
    assert estimate["reservation_nusd"] == 6144000
    assert estimate["worst_case_nusd"] == 294912000
    assert not service.calls
    for i, body in enumerate(bodies):
        assert json.loads(body) == dict(model=service.model, input=str(i), max_output_tokens=512,
                                        store=False, truncation="disabled", tools=[], tool_choice="none")
    with pytest.raises(ValueError):
        plan(trials()*2, service, 1)
    with pytest.raises(ValueError):
        request(service.model, "", service.tariff)


@pytest.mark.parametrize("budget,n", [(0, 0), (6143999, 0), (6144000, 1),
                                     (7393999, 1), (7394000, 2), (70000000, 48)])
def test_reservations(tmp_path, budget, n):
    service = Spy()
    result = execute(tmp_path/"run", trials(), service, budget, "start")
    assert result["received"] == len(service.calls) == n
    assert result["spent_nusd"] == 1250000*n
    assert result["state"] == ("budget_stop" if n < 48 else "complete")
    assert result == execute(tmp_path/"run", trials(), service, budget, "resume")
    assert len(service.calls) == n


def test_resume_and_audit(tmp_path):
    path = tmp_path/"run"
    service = Spy()
    args = path, trials(), service, 70000000
    prefix = execute(*args, "start", 7)
    assert prefix["received"] == 7 and prefix["unsent"] == 41
    assert prefix == execute(*args, "audit")
    assert len(service.calls) == 7
    full = execute(*args, "resume")
    assert full["records"][:7] == prefix["records"]
    assert len(set(service.calls)) == len(service.calls) == 48
    assert full == execute(*args, "audit")
    refs = {("fixture", str(i)): {"value": 0} for i in range(48)}
    result = evaluate(trials(), refs, full)
    assert result["totals"]["cost_nusd"] == 60000000
    assert all(r["statuses"] == {"invalid_schema": 16} for r in result["conditions"].values())
    with pytest.raises(FileExistsError):
        execute(*args, "start")


def test_uncertain_never_retried(tmp_path):
    class Interrupted(Spy):
        def send(self, body):
            super().send(body)
            raise TimeoutError
    service = Interrupted()
    args = tmp_path/"run", trials(), service, 70000000
    with pytest.raises(TimeoutError):
        execute(*args, "start")
    for mode in ("audit", "resume"):
        with pytest.raises(ValueError, match="uncertain"):
            execute(*args, mode)
    assert len(service.calls) == 1


def test_parallel_reservation_cannot_resubmit(tmp_path):
    class Concurrent(Spy):
        def send(self, body):
            with pytest.raises(ValueError, match="uncertain"):
                execute(tmp_path/"run", trials(), self, 6144000, "resume")
            return super().send(body)
    service = Concurrent()
    execute(tmp_path/"run", trials(), service, 6144000, "start")
    assert len(service.calls) == 1


@pytest.mark.parametrize("change", ["budget", "model", "rate", "order", "receipt", "delete"])
def test_resume_refuses_drift(tmp_path, change):
    path, service, population, budget = tmp_path/"run", Spy(), trials(), 70000000
    execute(path, population, service, budget, "start", 1)
    if change == "budget":
        budget += 1
    elif change == "model":
        service.model = "other"
    elif change == "rate":
        service.tariff = replace(service.tariff, output_rate=1)
    elif change == "order":
        population.reverse()
    else:
        with sqlite3.connect(path/"ledger.sqlite") as db:
            db.execute("DELETE FROM trials" if change == "delete" else "UPDATE trials SET receipt=x'00'")
        db.close()
    with pytest.raises(ValueError):
        execute(path, population, service, budget, "resume")
    assert len(service.calls) == 1


@pytest.mark.parametrize("field,value", [
    ("input_tokens", True), ("total_tokens", 999), ("input_tokens", 4097), ("output_tokens", -1),
    ("output_tokens", 513), ("input_tokens_details", {}), ("input_tokens_details", {"cached_tokens": 1001}),
    ("output_tokens_details", {"reasoning_tokens": 101})])
def test_counter_errors(field, value):
    obj = response()
    obj["usage"][field] = value
    with pytest.raises(ValueError):
        parse(obj)


def test_unknown_reasoning_is_not_zero():
    obj = response()
    del obj["usage"]["output_tokens_details"]
    row = parse(obj)
    assert row["reasoning_tokens"] is None and row["cost_nusd"] == 1250000
    assert summarize([dict(row, elapsed_ns=1)])["reasoning_tokens"] is None


def test_refusal_and_incomplete_kept():
    obj = response()
    obj["output"][0]["content"] = [{"type": "refusal", "refusal": "declined"}]
    assert parse(obj)["status"] == "service_refusal"
    obj.update(status="incomplete", incomplete_details={"reason": "max_output_tokens"})
    obj["output"] = [{"type": "reasoning"}]
    result = parse(obj)
    assert result["status"] == "budget_exceeded" and result["cost_nusd"] == 1250000
    assert result["raw"] == ""


@pytest.mark.parametrize("fault", ["id", "model", "tool", "usage"])
def test_bad_receipt_persisted_before_stop(tmp_path, fault):
    class Broken(Spy):
        def send(self, body):
            obj = json.loads(super().send(body))
            if fault == "id":
                obj["id"] = "repeated"
            if fault == "model":
                obj["model"] = "other"
            if fault == "tool":
                obj["output"] = [{"type": "function_call"}]
            if fault == "usage":
                del obj["usage"]
            return json.dumps(obj).encode()
    service = Broken()
    for mode in ("start", "resume"):
        with pytest.raises((ValueError, KeyError)):
            execute(tmp_path/"run", trials(), service, 70000000, mode)
    assert len(service.calls) == (2 if fault == "id" else 1)
