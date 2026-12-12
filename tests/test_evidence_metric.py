from pathlib import Path

import pytest

from rtlprep.evidence_catalog import load_catalog, read_metric, validate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def sample():
    data, digest = load_catalog(ROOT / "evidence/opentitan-arbiters-pr280.json")
    item = next(r for r in data["items"] if r["id"] == "opentitan.prim_arbiter_ppc.n5.ports")
    return (data, digest), item, {"item_id": item["id"], "metric": "grants", "kind": item["kind"],
                                  "revision": item["subject"]["revision"], "scope": item["scope"]}


def test_read_recorded_metric_and_preserve_scope(sample):
    catalog, item, args = sample
    row = read_metric(catalog, **args)
    assert row["state"] == "recorded" and row["value"] == 14
    assert row["evidence"]["provenance"] == item["provenance"]
    row["evidence"]["limits"].clear()
    assert item["limits"]


def test_recorded_zero_and_missing_metric_are_distinct(sample):
    catalog, item, args = sample
    item["metrics"]["grants"] = 0
    validate(catalog[0])
    known = read_metric(catalog, **args)
    absent = read_metric(catalog, **{**args, "metric": "retirement_cycles"})
    assert known["state"] == "recorded" and known["value"] == 0
    assert absent["state"] == "metric_absent" and absent["value"] is None
    assert absent["evidence"]["subject"] == item["subject"]


def test_wrong_guards_and_unknown_id_do_not_expose_a_value(sample):
    catalog, _, args = sample
    mismatch = read_metric(catalog, **{**args, "revision": "0"*40, "kind": "formal_proof", "scope": "a different profile"})
    assert mismatch["state"] == "guard_mismatch" and mismatch["value"] is None
    assert mismatch["mismatched_guards"] == ["kind", "revision", "scope"] and "evidence" not in mismatch
    absent = read_metric(catalog, **{**args, "item_id": "unknown"})
    assert absent["state"] == "item_absent" and absent["value"] is None


def test_selector_validation_refuses_empty_or_unpinned_guards(sample):
    catalog, _, args = sample
    with pytest.raises(ValueError, match="metric guards"):
        read_metric(catalog, **{**args, "revision": "main"})
