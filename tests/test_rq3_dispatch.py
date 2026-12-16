import json
from pathlib import Path

import pytest

from scripts import rq3_dispatch as job, rq3_standard as sync
from scripts.rehearse_rq3_standard import fixture
from scripts.run_rq3_dry import digest


def test_manual_only():
    workflow = Path(".github/workflows/rq3-pilot.yaml").read_text()
    events = workflow.split("\non:\n")[1].split("\npermissions:")[0]
    assert [s for s in events.splitlines() if s.startswith("  ") and not s.startswith("   ")] == [
        "  workflow_dispatch:"]
    assert "default: check" in events
    for guard in ("github.run_attempt == 1", "github.ref == 'refs/heads/main'",
                  "github.actor == 'Antoine310'", "environment: rtlprep-rq3",
                  'test "$(cat runs.txt)" = "$GITHUB_RUN_ID"', "persist-credentials: false"):
        assert guard in workflow
    steps = workflow.split("\n      - ")[1:]
    exposed = [step for step in steps if "secrets." in step]
    assert len(exposed) == 2 and "test -n" in exposed[0]
    assert "if: inputs.mode == 'pilot-110592000-nUSD'" in exposed[1]
    assert "rq3_dispatch pilot" in exposed[1]
    assert "ledger.sqlite" not in workflow and "public-results/*.json" in workflow


@pytest.fixture
def dispatch(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for k in ("GITHUB_RUN_ID", "GITHUB_SHA", "OPENAI_API_KEY"):
        monkeypatch.setenv(k, "dummy-" + k)
    block = [("w4-0-B", a, dict(id=digest(a.encode()), text=a)) for a in "ABC"]
    monkeypatch.setattr(job, "ordered", lambda _: block)
    calls = []

    def transport(path, data):
        calls.append(path)
        return fixture(path, data)

    monkeypatch.setattr(sync, "openai", transport)
    return calls


def test_six_and_no_repeat(dispatch, monkeypatch):
    job.pilot()
    with pytest.raises(FileExistsError):
        job.pilot()
    monkeypatch.setattr(job, "audit", lambda *args: {"received": 3})
    job.export()
    files = list(Path("public-results").glob("*-[012].json"))
    assert len(files) == 6 and dispatch == [sync.COUNT, sync.GENERATE]*6
    for file in files:
        row = json.loads(file.read_text())
        assert row["input_tokens"] == 1000 and row["reasoning_tokens"] == 40
        assert "response_id" not in row and "dummy-" not in file.read_text()


def test_timeout_stops_both_models(dispatch, monkeypatch):
    def timeout(*args):
        raise TimeoutError
    monkeypatch.setattr(sync, "openai", timeout)
    with pytest.raises(TimeoutError):
        job.pilot()
    with pytest.raises(ValueError, match="uncertain"):
        job.export()
    assert not Path("gpt-6.1-terra").exists()
    assert json.loads(Path("public-results/gpt-6.2-sol-0.json").read_text())["status"] == "unverified"


def test_reject_price_change(dispatch, monkeypatch):
    monkeypatch.setitem(job.LIMITS, "gpt-6.2-sol", 73728001)
    with pytest.raises(ValueError, match="price drift"):
        job.pilot()
    assert not dispatch


def test_reject_archive_change(dispatch):
    Path("17019296871.zip").write_bytes(b"other")
    with pytest.raises(ValueError, match="archive drift"):
        job.prepare()
    assert not dispatch
