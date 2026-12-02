from copy import deepcopy
import json

import pytest

from rtlprep.census_query import INPUTS
from rtlprep.omission_knowledge import PRODUCERS, build_catalog, load_catalog, query_catalog


def fixture():
    reports = {pr: {"schema_version": 1, "historical_graph_promoted": False,
                    "new_historical_edges": 0, "items": []} for pr in PRODUCERS}
    local = {"ast_path": "/design/members/0", "classification": "selection_gate_missed_syntax",
             "historical_flat_assignment_id": None, "instance": "top.local"}
    refused = {"ast_path": "/design/members/1", "classification": "unsupported_target",
               "historical_flat_assignment_id": None, "instance": "top.refused"}
    reports[146]["items"] = [local, refused]
    reports[147]["items"] = [{**local, "candidate": {"model_domain": "defined_binary_inputs_only"}}]
    reports[148]["items"] = [{**local, "reason": "outside_specialized_contract"}]
    reports[153].update(new_records=0, items=[{"receipt": deepcopy(refused), "native_evidence": {"producer_pr": 108}}])
    return reports, dict.fromkeys(INPUTS, "1" * 64)


def test_catalog_preserves_evidence_classes_and_refusal_rows():
    reports, hashes = fixture()
    before = deepcopy(reports)
    catalog = build_catalog(reports, hashes)
    local, refused = catalog["items"]
    assert local["evidence"]["status"] == "binary_local_candidate"
    assert refused["evidence"]["status"] == "prior_positional_evidence"
    assert local["producer_refusals"][0]["reason"] == "outside_specialized_contract"
    assert catalog["source_reports"]["153"]["report"] == reports[153]
    assert reports == before


@pytest.mark.parametrize("change, message", [
    (lambda x: x.pop(151), "missing or unexpected omission producer"),
    (lambda x: x[146]["items"][0].update(historical_flat_assignment_id=1), "invalid or duplicate omission identity"),
    (lambda x: x[149].update(new_historical_edges=1), "invalid omission report"),
    (lambda x: x[148]["items"][0].update(ast_path="/design/members/2"), "unproven local occurrence"),
    (lambda x: x[148]["items"][0].update(candidate={}), "ambiguous native verdict"),
    (lambda x: x[149]["items"].append(deepcopy(x[147]["items"][0])), "duplicate omission evidence"),
    (lambda x: x[153]["items"].clear(), "unresolved catalog population"),
])
def test_catalog_refuses_incomplete_or_conflicting_provenance(change, message):
    reports, hashes = fixture()
    change(reports)
    with pytest.raises(ValueError, match=message):
        build_catalog(reports, hashes)


def test_query_returns_exact_native_and_paginates():
    catalog = build_catalog(*fixture())
    page = query_catalog(catalog, limit=1)
    assert page["total"] == 2 and page["next_offset"] == 1
    result = query_catalog(catalog, instance="top.local", include_native=True)
    assert result["total"] == 1
    assert result["items"][0]["native_evidence"] == catalog["source_reports"]["147"]["report"]["items"][0]
    assert query_catalog(catalog, instance="top")["total"] == 0
    assert query_catalog(catalog, ast_path="/design/members/99")["total"] == 0


@pytest.mark.parametrize("kwargs", [
    {"limit": 0}, {"limit": 101}, {"offset": -1},
    {"ast_path": "/tmp/file.json"}, {"status": "proved"}, {"include_native": 1},
])
def test_query_rejects_invalid_page_or_filter(kwargs):
    with pytest.raises(ValueError):
        query_catalog(build_catalog(*fixture()), **kwargs)


def test_loader_refuses_tampered_receipt_digest(tmp_path):
    catalog = build_catalog(*fixture())
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog))
    assert load_catalog(path) == catalog
    catalog["items"][0]["evidence"]["native_row_sha256"] = "0" * 64
    path.write_text(json.dumps(catalog))
    with pytest.raises(ValueError, match="provenance disagreement"):
        load_catalog(path)
