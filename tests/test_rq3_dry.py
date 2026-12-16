import ctypes.util
from hashlib import sha256
from itertools import permutations
import json
import subprocess
import sys

import pytest

from scripts import run_rq3_dry as dry


def test_order_and_arms():
    assert set(dry.ORDERS) == {"".join(p) for p in permutations("ABC")}
    for block, order in enumerate(dry.ORDERS):
        plan = dry.schedule(block)
        assert len(set(plan)) == len(plan) == 48
        for i in range(0, 48, 3):
            assert len({key[:2] for key in plan[i:i+3]}) == 1
            assert "".join(key[2] for key in plan[i:i+3]) == order
    with pytest.raises(ValueError):
        dry.schedule(-1)
    inputs = dry.packets("common", "source", "one", {"declarations": []}, [{"fact": 1}])
    a, b, c = (json.loads(inputs[arm]) for arm in "ABC")
    assert a == dict(instruction="common", rtl="source", question="one")
    assert b == dict(a, index={"declarations": []})
    assert c == dict(b, mcp=[{"fact": 1}])


def test_refuse_mutated_shared_input(tmp_path, monkeypatch):
    folder = tmp_path/"in"/"fixture"
    from rtlprep.pilot_conditions import CONDITIONS
    for arm, names in CONDITIONS.items():
        (folder/arm).mkdir(parents=True)
        for name in names:
            (folder/arm/name).write_bytes(b"sample")
    expected = {p.relative_to(folder).as_posix(): sha256(b"sample").hexdigest()
                for p in folder.rglob("*") if p.is_file()}
    monkeypatch.setattr(dry, "BUNDLES", {"fixture": dry.digest(dry.encode(expected))})
    dry.snapshot(folder.parent, tmp_path/"out")
    for arm in CONDITIONS:
        (folder/arm/"pilot.sv").write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed public bundle"):
        dry.snapshot(folder.parent, tmp_path/"tamper")
    (folder/"C"/"oracle.json").touch()
    with pytest.raises(ValueError, match="unexpected"):
        dry.snapshot(folder.parent, tmp_path/"leak")


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="Linux libseccomp required by the offline probe")
def test_real_probe_checks_denials_before_acknowledgment():
    payload = b"public fixture"
    status, raw = dry.probe(payload, len(payload), 5)
    assert status == "response"
    assert json.loads(raw) == {"dry_run_sha256": sha256(payload).hexdigest()}


def test_failure_accounting(monkeypatch):
    def timeout(*args, **kwargs):
        assert kwargs["env"] == {} and kwargs["close_fds"]
        raise subprocess.TimeoutExpired("probe", 1)

    monkeypatch.setattr(dry.subprocess, "run", timeout)
    assert dry.probe(b"abc", 2, 1) == ("budget_exceeded", None)
    assert dry.probe(b"abc", 3, 1) == ("timeout", None)
    for code, out, err in [(0, b"wrong", b""), (1, b"", b""), (0, b"", b"error")]:
        def bad(*args, **kwargs):
            return subprocess.CompletedProcess("probe", code, out, err)
        monkeypatch.setattr(dry.subprocess, "run", bad)
        assert dry.probe(b"abc", 3, 1) == ("integration_error", None)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux checkpoint lock")
def test_checkpoint_resume_and_drift(tmp_path, monkeypatch):
    calls = []

    def interrupted(data, limit, timeout):
        if len(calls) == 7:
            raise KeyboardInterrupt
        calls.append(data)
        return "integration_error", None

    inputs = {k: ("example", dry.encode(k)) for k in dry.PLAN}
    dest = tmp_path/"run"
    monkeypatch.setattr(dry, "probe", interrupted)
    with pytest.raises(KeyboardInterrupt):
        dry.execute(dest, inputs, [], 0, 4096, 5)
    assert not (dest/"journal.json").exists()

    def resumed(data, limit, timeout):
        calls.append(data)
        return "timeout", None

    monkeypatch.setattr(dry, "probe", resumed)
    dry.execute(dest, inputs, [], 0, 4096, 5)
    journal = (dest/"journal.json").read_bytes()
    assert [r["status"] for r in json.loads(journal)] == ["integration_error"]*7 + ["timeout"]*41
    dry.execute(dest, inputs, [], 0, 4096, 5)
    assert (dest/"journal.json").read_bytes() == journal
    assert len(calls) == len(set(calls)) == 48
    with pytest.raises(ValueError, match="checkpoint mismatch"):
        dry.execute(dest, inputs, [], 1, 4096, 5)
    changed = {**inputs, dry.PLAN[-1]: ("example", b"different")}
    with pytest.raises(ValueError, match="checkpoint mismatch"):
        dry.execute(dest, changed, [], 0, 4096, 5)
    path = dest/"run.json"
    state = json.loads(path.read_bytes())
    state["trials"].pop()
    path.write_bytes(dry.encode(state))
    with pytest.raises(ValueError, match="checkpoint mismatch"):
        dry.execute(dest, inputs, [], 0, 4096, 5)


def test_reconstruction_refuses_self_consistent_wrong_receipt(tmp_path, monkeypatch):
    from scripts import audit_rq3_dry as replay

    plan = dry.schedule(4)
    inputs = {k: ("source", dry.encode(k)) for k in plan}

    def ack(data, *args):
        return "response", dry.encode(dict(dry_run_sha256=dry.digest(data))).decode()

    def expected(folder):
        return {(q, c): (data, s) for (v, q, c), (s, data) in inputs.items() if v == folder.name}

    monkeypatch.setattr(dry, "probe", ack)
    monkeypatch.setattr(replay, "expected", expected)
    dry.execute(tmp_path, inputs, [], 4, 1024, 1)
    assert replay.audit(tmp_path, tmp_path, 4)["order"] == "CAB"
    inputs[plan[0]] = ("source", b"leaked")
    with pytest.raises(ValueError, match="receipt"):
        replay.audit(tmp_path, tmp_path, 4)
