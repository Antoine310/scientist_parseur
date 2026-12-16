import json
from pathlib import Path

import pytest

from scripts import rq3_standard as sync
from scripts.rehearse_rq3_standard import fixture, loopback
from scripts.run_rq3_dry import digest

SOL, TERRA = "gpt-6.2-sol", "gpt-6.1-terra"


def trials():
    return [("w4-0-B", arm, dict(id=digest(arm.encode()), text=arm)) for arm in "ABC"]


def test_bounds():
    assert set(sync.RATES) == {SOL, TERRA}
    assert sync.quote(SOL)["pilot"] == 73728000
    assert sync.quote(TERRA)["pilot"] == 36864000
    assert sum(sync.quote(m)["full_including_pilot"] for m in sync.RATES) == 1769472000


def test_schedule(monkeypatch):
    cases = {f"w{w}-{suffix}-{q}": {"arms": {a: [w, suffix, q, a] for a in "ABC"}}
             for w in (4, 8) for suffix in (0, 1) for q in "ABCD"}
    monkeypatch.setattr(sync, "packets", lambda path: cases)
    block = sync.ordered(Path("ignored"))
    assert [r[:2] for r in block[:3]] == [("w4-0-B", a) for a in "ABC"]
    assert block[3:] == [r for r in sync.schedule(cases) if r[0] != "w4-0-B"]


@pytest.mark.parametrize("model,expected", [(SOL, 3000000), (TERRA, 1500000)])
def test_http_and_offline(model, expected, tmp_path):
    with loopback() as (transport, calls):
        service = sync.Standard(model, transport, simulated=True)
        args = tmp_path/"campaign", trials(), service, 100000000
        result = sync.execute(*args, "start", limit=1)
        assert result["spent_nusd"] == expected
        assert result["records"][0]["reasoning_tokens"] == 40
        assert len(calls) == 2
        assert sync.execute(*args, "resume")["spent_nusd"] == 3*expected
        assert len(calls) == 6
        with pytest.raises(ValueError, match="campaign drift"):
            sync.execute(args[0], args[1], sync.Standard(model, simulated=False), args[3], "audit")
        assert len(calls) == 6


@pytest.mark.parametrize("count", [True, -1, 0, 2049, 0.1])
def test_preflight_stops_generation(count):
    calls = []

    def transport(path, data):
        calls.append(path)
        return sync.compact(dict(object="response.input_tokens", input_tokens=count))

    provider = sync.Standard(SOL, transport, simulated=True)
    with pytest.raises(ValueError):
        provider.send(provider.prepare("dummy"))
    assert calls == [sync.COUNT]


@pytest.mark.parametrize("field,value", [
    ("service_tier", "priority"), ("model", TERRA), ("cache_write_tokens", 128),
    ("cache_write_tokens", False), ("cached_tokens", 12), ("count", 999)])
def test_unexpected_receipt(field, value):
    service = sync.Standard(SOL, fixture, simulated=True)
    receipt = json.loads(service.send(service.prepare("dummy")))
    response = json.loads(receipt["response"])
    if field in ("service_tier", "model"):
        response[field] = value
    elif field == "count":
        receipt["count"] = json.dumps(dict(object="response.input_tokens", input_tokens=value))
    else:
        response["usage"]["input_tokens_details"][field] = value
    receipt["response"] = json.dumps(response)
    with pytest.raises(ValueError):
        service.parse(sync.compact(receipt))


def test_no_key_or_transport_when_not_authorized(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    for amount in (None, 0, 73728001):
        with pytest.raises(ValueError, match="explicit amount"):
            sync.live(trials(), SOL, tmp_path/"run", "pilot", amount)
    with pytest.raises(ValueError, match="missing API key"):
        sync.live(trials(), SOL, tmp_path/"run", "pilot", 73728000)
    assert not (tmp_path/"run").exists()
    with pytest.raises(ValueError, match="transport mismatch"):
        sync.Standard(SOL, sync.openai, simulated=True)
    with pytest.raises(ValueError, match="offline"):
        sync.Standard(SOL, simulated=False).send(b"{}")


@pytest.mark.parametrize("status", [301, 307, 400, 401, 429, 500])
def test_no_redirect_or_retry(status):
    class Response:
        def __init__(self):
            self.calls = 0

        def request(self, *args):
            self.calls += 1

        def getresponse(self):
            self.status = status
            return self

        def close(self):
            self.closed = True

    connection = Response()
    with pytest.raises(ValueError, match="HTTP"):
        sync.post(connection, sync.GENERATE, b"{}", {})
    assert connection.closed and connection.calls == 1


def test_pilot_and_resume_with_stubbed_https(tmp_path, monkeypatch):
    calls = []

    class Local:
        status = 200

        def __init__(self, host, timeout):
            assert host == "api.openai.com" and timeout == 120

        def request(self, method, path, body, headers):
            assert method == "POST" and headers["Authorization"] == "Bearer dummy-marker"
            self.reply = fixture(path, body)
            calls.append(path)

        def getresponse(self):
            return self

        def read(self, size):
            return self.reply[:size]

        def close(self):
            pass

    monkeypatch.setattr(sync, "HTTPSConnection", Local)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy-marker")
    folder = tmp_path/"run"
    block = trials()+[("w4-1-D", "A", dict(text="more", id=digest(b"more")))]
    assert sync.live(block, SOL, folder, "pilot", 73728000)["received"] == 3
    assert len(calls) == 6
    with pytest.raises(ValueError, match="explicit amount"):
        sync.live(block, SOL, folder, "continue", 73728000)
    assert sync.live(block, SOL, folder, "continue", 1179648000)["received"] == 4
    assert calls == [sync.COUNT, sync.GENERATE]*4
    assert b"dummy-marker" not in (folder/"ledger.sqlite").read_bytes()
