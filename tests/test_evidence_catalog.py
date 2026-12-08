from copy import deepcopy
from pathlib import Path
import subprocess
import sys

import pytest

from rtlprep.evidence_catalog import load_catalog, query_catalog, validate
from rtlprep.mcp_data import ReadOnlyRtl

CATALOG = Path(__file__).resolve().parents[1] / "evidence" / "main244.json"


@pytest.fixture
def catalog():
    return load_catalog(CATALOG)


def test_same_query_contract_for_distinct_rtl_revisions(catalog):
    page = query_catalog(catalog, kind="formal_proof", limit=1)
    followup = query_catalog(catalog, kind="formal_proof", limit=1, offset=page["next_offset"])
    first, second = page["items"][0], followup["items"][0]
    assert page["total"] == followup["total"] == 2
    assert followup["next_offset"] is None
    assert first["subject"]["design"] == "CV32E40P"
    assert second["subject"]["design"] == "CVA6"
    assert first["subject"]["revision"] != second["subject"]["revision"]
    assert page["catalog_sha256"] == followup["catalog_sha256"] == catalog[1]
    assert query_catalog(catalog, design="CVA6", item_id=first["id"])["total"] == 0


@pytest.mark.parametrize(("field", "value"), [
    ("kind", "simulation_observation"), ("scope", ""), ("assumptions", []),
    ("limits", []), ("metrics", {"count": True}),
    ("provenance", {"report": "arbitrary.json"}),
])
def test_reject_ambiguous_evidence(catalog, field, value):
    invalid = deepcopy(catalog[0])
    invalid["items"][0][field] = value
    with pytest.raises(ValueError, match="Evidence catalog:"):
        validate(invalid)


def test_duplicate_ids_and_invalid_pointers_rejected(catalog):
    invalid = deepcopy(catalog[0])
    invalid["items"][1]["id"] = invalid["items"][0]["id"]
    with pytest.raises(ValueError, match="repeated ID"):
        validate(invalid)
    invalid = deepcopy(catalog[0])
    invalid["items"][1]["provenance"]["pointer"] = "/wrong/~2"
    with pytest.raises(ValueError, match="report provenance"):
        validate(invalid)


def test_scope_and_negative_observations_survive_queries(catalog):
    rows = query_catalog(catalog, kind="trace_field_comparison")["items"]
    assert len(rows) == 6
    assert [row["metrics"] for row in rows if row["verdict"] == "discrepant"] == [
        {"trajectories": 8, "operations": 36, "inversions": 36}
    ]
    assert sum(row["verdict"] == "unqualified" for row in rows) == 2
    rows[0]["provenance"].clear()
    assert query_catalog(catalog, kind="trace_field_comparison")["items"][0]["provenance"]


def test_cli_and_snapshot_catalog_only(catalog):
    import json

    response = subprocess.run(
        [sys.executable, "-m", "rtlprep", "evidence-catalog", str(CATALOG), "--design", "CVA6"],
        check=True, capture_output=True, text=True,
    )
    snapshot = ReadOnlyRtl(evidence_catalog_file=CATALOG)
    assert snapshot.capabilities()["evidence_catalog_available"] is True
    assert snapshot.capabilities()["graph_available"] is False
    assert snapshot.evidence_items(design="CVA6") == json.loads(response.stdout)
    assert snapshot.evidence_items(design="CVA6") == query_catalog(catalog, design="CVA6")
    with pytest.raises(ValueError, match="invalid limit"):
        snapshot.evidence_items(limit=51)
