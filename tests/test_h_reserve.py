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
