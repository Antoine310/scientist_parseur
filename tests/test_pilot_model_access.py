import hashlib
import json
from pathlib import Path

import pytest

from scripts import pilot_model_access as access


def test_references():
    small, large = access.MODELS.values()
    old = Path("docs/local-agent-pilot-results.md").read_text()
    assert all(v in old for v in (small.revision, small.digest, access.RUNTIME.digest))
    calibration = json.loads(Path("benchmarks/runs/evidence-representation-pr279/calibration-3b.json").read_text())
    assert calibration["model"].split("@")[1] == large.revision
    assert calibration["weights_sha256"] == large.digest


def test_refusals(tmp_path):
    p = tmp_path/"candidate"
    spec = access.Artifact("demo", 3, hashlib.sha256(b"abc").hexdigest())
    assert access.inspect(None, spec)["status"] == "not_supplied"
    assert access.inspect(p, spec)["status"] == "missing"
    assert access.inspect(tmp_path, spec)["status"] == "not_regular"
    p.write_bytes(b"ab")
    assert access.inspect(p, spec)["status"] == "size_mismatch"
    p.write_bytes(b"abd")
    assert access.inspect(p, spec)["status"] == "digest_mismatch"
    link = tmp_path/"alias"
    link.symlink_to(p)
    assert access.inspect(link, spec)["status"] == "not_regular"
    with pytest.raises(ValueError):
        access.inventory(None, {"unregistered": p})


def test_pair_is_not_an_inference(tmp_path, monkeypatch):
    file = tmp_path/"private-path"
    file.write_bytes(b"abc")
    spec = access.Artifact("demo", 3, hashlib.sha256(b"abc").hexdigest())
    monkeypatch.setattr(access, "RUNTIME", spec)
    monkeypatch.setattr(access, "MODELS", {"demo": spec})
    for engine, weight, expected in [(file, file, True), (None, file, False), (file, None, False)]:
        result = access.inventory(engine, {"demo": weight})
        assert "private-path" not in json.dumps(result)
        row = result["models"]["demo"]
        assert row["artifacts_verified"] is expected
        assert row["inference"] == "not_run" and row["eligibility"] == "not_assessed"
