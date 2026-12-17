import json
from pathlib import Path

import pytest

from scripts import rq3_halt_run as run
from scripts.rehearse_rq3_standard import fixture


def dispatch(index, phase):
    return dict(display_title="RQ3-7T-"+phase, id=index, actor={"login": "Antoine310"},
                head_branch="main", head_sha="sha", event="workflow_dispatch", run_attempt=1,
                conclusion="success")


def test_phase_order_and_uniqueness():
    vr, full = dispatch(1, "VR"), dispatch(2, "F")
    run.history([vr], "VR", 1, "sha")
    run.history([full, vr, dispatch(0, "check")], "F", 2, "sha")
    for rows in ([full], [vr, full, full], [dict(vr, conclusion="failure"), full],
                 [dict(vr, head_sha="x"), full], [vr, dict(full, run_attempt=2)],
                 [vr, dict(full, head_branch="other")]):
        with pytest.raises(ValueError):
            run.history(rows, "F", 2, "sha")


def test_balanced_pairs():
    vr = list(run.schedule("VR"))
    full = list(run.schedule("F"))
    assert len(set(vr+full)) == 72 and len(vr) == 48 and len(full) == 24
    assert all(arm == "F" for _, _, arm in full)
    for i in range(0, 48, 4):
        assert "".join(a for _, _, a in vr[i:i+4]) == ("VRRV" if i%8 == 0 else "RVVR")


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_RUN_ID", "mock")
    monkeypatch.setenv("GITHUB_SHA", "mock")
    return {(k, a): k+a for phase in run.CAP for k, _, a in run.schedule(phase)}


@pytest.mark.parametrize("phase,expected", [("VR", 48), ("F", 24)])
def test_mock(local, phase, expected):
    run.collect(local, phase, fixture, simulated=True)
    root = run.ROOT
    assert json.loads((root/"complete.json").read_text())["received"] == expected
    assert len(list(root.glob("*-start.json"))) == expected
    assert "response_id" not in (root/"trial-00.json").read_text()
    with pytest.raises(FileExistsError):
        run.collect(local, phase, fixture, simulated=True)


@pytest.mark.parametrize("n,available", [(1000, 22479999), (4097, 1000000000)])
def test_reject_before_generation(local, n, available):
    calls = []

    def spy(path, data):
        calls.append(path)
        return json.dumps(dict(input_tokens=n, object="response.input_tokens")).encode()
    run.ROOT.mkdir()
    rate = run.replace(run.RATES[run.MODELS[0]], input_cap=4096)
    r = run.Reserved(spy, rate, available, "one", {})
    with pytest.raises(ValueError):
        r.send(run.COUNT, b"")
        r.send(run.GENERATE, b"")
    assert calls == [run.COUNT] and not (run.ROOT/"one-start.json").exists()


def test_timeout_keeps_uncertain_slot(local):
    def fail(path, data):
        if path == run.GENERATE:
            raise TimeoutError
        return fixture(path, data)
    with pytest.raises(TimeoutError):
        run.collect(local, "VR", fail, simulated=True)
    assert (run.ROOT/"trial-00-start.json").is_file()
    assert not (run.ROOT/"trial-00.json").exists()


def test_secret_is_scoped():
    text = Path(".github/workflows/rq3-halt.yaml").read_text()
    assert "on:\n  workflow_dispatch:" in text and "default: check" in text
    assert "github.ref == 'refs/heads/main'" in text and "github.run_attempt == 1" in text
    steps = [s for s in text.split("\n      - ") if "secrets." in s]
    assert len(steps) == 2 and "test -n" in steps[0]
    assert "rq3_halt_run collect" in steps[1] and "inputs.mode == 'VR' || inputs.mode == 'F'" in steps[1]
