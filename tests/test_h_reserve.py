"""Synthetic public controls only, no held-out files required."""
import pytest

from scripts.h_plan import ROOT, summary


def test_family_units():
    raw = (ROOT/"plan.json").read_bytes()
    strata = summary(raw)["strata"]
    for k, total in [("families", 12), ("questions", 64), ("abstentions", 16),
                     ("configurations", 16), ("transitions_per_simulator", 16384)]:
        assert sum(d[k] for d in strata.values()) == total
    with pytest.raises(ValueError):
        summary(raw.replace(b"[4, 2]", b"[8, 1]"))


def test_pair_mutations():
    from scripts.h_controls import run
    from scripts.h_verify import profile

    assert len(set(run()["synthetic_rejections"])) == 6
    with pytest.raises(ValueError):
        profile(b"parameter bit MODE = 1'b0"*2)


def test_receipt_identity(tmp_path, monkeypatch):
    from scripts import h_receipt

    assert h_receipt.public()["configurations"] == 8
    for name in ("plan.json", "receipt.json"):
        raw = (ROOT/name).read_bytes()
        (tmp_path/name).write_bytes(raw.replace(b"8192", b"8191"))
    monkeypatch.setattr(h_receipt, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        h_receipt.public()
