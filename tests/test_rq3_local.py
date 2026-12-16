"""Public controls and malformed metadata. Unit tests never launch a model."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from scripts import run_rq3_local as local


def test_controls_keep_original_order_and_threshold():
    spec, plan = local.calibration_plan()
    old = json.loads(Path("benchmarks/runs/evidence-representation-pr279/calibration-3b.json").read_bytes())
    assert old["order"] == list(plan)
    assert spec["minimum_exact"] == 7 and spec["input_token_cap"] == 384
    assert all(body["max_tokens"] == 48 and not body["cache_prompt"] for body in plan.values())
    assert local.controls.summarize(spec, old["completions"])["qualified"]
    small = json.loads(Path("benchmarks/runs/agent-calibration-pr250.json").read_bytes())
    assert not local.controls.summarize(spec, small["completions"])["qualified"]


def test_one_envelope_no_tools():
    messages = []
    for arm in "ABC":
        raw = local.encode(dict(question="?", rtl="fixture", arm=arm))
        body = local.pilot_body(raw)
        assert "tools" not in body and body["cache_prompt"] is False
        assert body.pop("messages") == [dict(role="user", content=raw.decode())]
        messages.append(body)
    assert messages[0] == messages[1] == messages[2]
    assert messages[0]["max_tokens"] == 192


def test_reservation_survives_failure(tmp_path, monkeypatch):
    def offline(*args):
        raise TimeoutError

    monkeypatch.setattr(local, "engine", offline)
    with pytest.raises(TimeoutError):
        local.submit(None, None, tmp_path, "same", {}, 10)
    with pytest.raises(FileExistsError):
        local.submit(None, None, tmp_path, "same", {}, 10)


def test_validate_usage_and_reject_drift():
    body = local.pilot_body(b"{}")
    usage = dict(prompt_tokens=7, completion_tokens=5, total_tokens=12,
                 prompt_tokens_details=dict(cached_tokens=0))
    response = dict(model="rq3-local", usage=usage, choices=[dict(finish_reason="length")])
    record = dict(response=response, request_sha256=local.sha256(local.encode(body)).hexdigest(),
                  token_count=7)
    assert local.validate(record, body, 7)["finish_reason"] == "length"
    for altered in [dict(token_count=6), dict(request_sha256="wrong"),
                    dict(response=dict(response, model="other"))]:
        with pytest.raises(ValueError):
            local.validate(dict(record, **altered), body, 7)
    with pytest.raises(ValueError):
        local.validate(record, body, 6)
    for field in [dict(total_tokens=13), dict(prompt_tokens_details={"cached_tokens": 1}),
                  dict(completion_tokens=193, total_tokens=200)]:
        with pytest.raises(ValueError):
            local.validate(dict(record, response=dict(response, usage=dict(usage, **field))), body, 7)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux filter")
def test_network_filter_checks_before_server():
    import ctypes.util
    if not ctypes.util.find_library("seccomp"):
        pytest.skip("libseccomp missing")
    subprocess.run([sys.executable, "-ISB", str(local.LAUNCHER), "/usr/bin/true", "unused"],
                   env={}, check=True, timeout=5)
