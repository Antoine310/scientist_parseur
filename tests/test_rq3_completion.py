from hashlib import sha256
import json
from pathlib import Path

import pytest

from scripts import rq3_completion as job
from scripts.rehearse_rq3_standard import fixture
from scripts.rq3_standard import COUNT, GENERATE


def block():
    rows = []
    for i in range(16):
        for arm in "ABC":
            text = str(i)+arm
            rows.append(("w4-0-B" if i == 0 else str(i), arm,
                         dict(text=text, id=sha256(text.encode()).hexdigest())))
    return rows


def test_disjoint_and_balanced():
    all_rows = block()
    groups = job.schedule(all_rows)
    assert [len(g) for g in groups.values()] == [45, 45, 3, 3, 3, 3]
    assert sum(job.reservations(groups).values()) == 1880064000
    for m in job.MODELS:
        assert groups["main", m] == all_rows[3:]
        for phase in ("BCA", "CAB"):
            assert groups[phase, m] == [all_rows["ABC".index(a)] for a in phase]
    groups["main", job.MODELS[0]].append(all_rows[0])
    with pytest.raises(ValueError):
        job.reservations(groups)


def test_drift(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("17064652220.zip").write_bytes(b"bad")
    with pytest.raises(ValueError, match="archive"):
        job.prior(block())
    with pytest.raises(ValueError, match="population"):
        job.schedule(block()[:-1]+block()[:1])
    with pytest.raises(ValueError, match="pilot"):
        job.schedule(block()[::-1])


def test_dispatch_once():
    current = dict(display_title="RQ3-7Q-"+job.MODE, id=1, head_sha="sha", head_branch="main",
                   actor={"login": "Antoine310"}, event="workflow_dispatch", run_attempt=1)
    job.history([current, {"display_title": "RQ3-7Q-check"}], 1, "sha")
    for bad in ([], [current, current], [dict(current, run_attempt=2)],
                [dict(current, id=2)], [dict(current, head_branch="other")]):
        with pytest.raises(ValueError):
            job.history(bad, 1, "sha")


@pytest.mark.parametrize("fail", [False, True])
def test_export_and_stop(tmp_path, monkeypatch, fail):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_RUN_ID", "mock")
    monkeypatch.setenv("GITHUB_SHA", "mock")
    calls = []

    def transport(endpoint, body):
        calls.append(endpoint)
        if fail and len(calls) == 4:
            raise TimeoutError
        return fixture(endpoint, body)

    groups = job.schedule(block())
    if fail:
        with pytest.raises(TimeoutError):
            job.collect(groups, transport, simulated=True)
        assert len(calls) == 4
        assert len(list(job.PUBLIC.glob("*-start.json"))) == 2
        assert len(list(job.PUBLIC.glob("*-0.json"))) == 1
    else:
        job.collect(groups, transport, simulated=True)
        assert calls == [COUNT, GENERATE]*102
        assert len(list(job.PUBLIC.glob("*.json"))) == 205
    with pytest.raises(FileExistsError):
        job.collect(groups, transport, simulated=True)
    assert json.loads((job.PUBLIC/"manifest.json").read_text())["simulated"]
    assert all("response_id" not in p.read_text() for p in job.PUBLIC.glob("*.json"))


def test_manual_gate():
    s = Path(".github/workflows/rq3-completion.yaml").read_text()
    assert "on:\n  workflow_dispatch:" in s and "default: check" in s
    assert "pull_request" not in s and "push:" not in s
    assert "github.ref == 'refs/heads/main'" in s and "github.run_attempt == 1" in s
    assert "environment: rtlprep-rq3" in s and "persist-credentials: false" in s
    steps = s.split("\n      - ")
    secret = [step for step in steps if "secrets." in step]
    assert len(secret) == 2 and "test -n" in secret[0]
    assert f"if: inputs.mode == '{job.MODE}'" in secret[1]
    assert "rq3_completion collect" in secret[1] and "path: measurements/*.json" in s
