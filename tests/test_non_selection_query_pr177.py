import json

import pytest

from rtlprep.census_query import INPUTS
from rtlprep.non_selection_query import load_catalog, query_catalog


def catalog():
    def row(ordinal, prior, refusal):
        return {"ast_path": f"/design/members/{ordinal}", "instance": "top",
                "source": {"file": "fixture.sv", "line": ordinal}, "census_row_sha256": "f" * 64,
                "admission": prior, "refusals": [{"contract": "158", "reason": "unresolved"}] if refusal else []}

    return {
        "scope": "non_selection_local_contract_catalog", "schema_version": 1,
        "input_sha256": {k: "a" * 64 for k in INPUTS},
        "sibling_detail_sha256": {k: "b" * 64 for k in ("156", "158", "173")},
        "items": [row(0, "173", True), row(1, None, True), row(2, None, False)],
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "functional_influence": "not_proven", "design_coverage": "not_measured",
        "counts": {"population": 3, "admitted": 1, "remaining": 2, "admitted_by_contract": {"158": 0, "173": 1},
                   "remaining_with_refusal": 1, "remaining_without_refusal": 1, "refusal_events": 2},
    }


def write(tmp_path, payload):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_filters_keep_prior_refusal_separate_from_admission(tmp_path):
    parsed = load_catalog(write(tmp_path, catalog()))
    response = query_catalog(parsed, admitted_by="173", refused_by="158")
    assert response["total"] == 1 and response["items"][0]["admission"] == "173"
    response["items"][0]["admission"] = None
    opened = query_catalog(parsed, status="open", limit=1)
    assert opened["total"] == 2 and opened["next_offset"] == 1
    assert opened["items"][0]["ast_path"] == "/design/members/1"
    assert query_catalog(parsed, status="open", refused_by="158")["total"] == 1
    assert query_catalog(parsed, status="open", offset=999)["items"] == []
    assert query_catalog(parsed, status="admitted")["total"] == 1


@pytest.mark.parametrize("kwargs", [{"limit": 101}, {"offset": -1}, {"ast_path": "relative/path"},
                                    {"refused_by": "../other"}, {"status": "proved"}, {"limit": True}])
def test_query_rejects_bad_filters(kwargs):
    with pytest.raises(ValueError, match="non-selection catalog"):
        query_catalog(catalog(), **kwargs)


@pytest.mark.parametrize("mutate", [
    lambda body: body["items"].reverse(),
    lambda body: body["items"][1].update(admission="999"),
    lambda body: body["items"][1]["refusals"].append(body["items"][1]["refusals"][0]),
    lambda body: body["counts"].update(remaining=0),
    lambda body: body["input_sha256"].update({"rtl_index.json": "wrong"}),
    lambda body: body.update(historical_graph_promoted=True),
])
def test_load_rejects_corrupted_evidence(tmp_path, mutate):
    payload = catalog()
    mutate(payload)
    with pytest.raises(ValueError, match="non-selection catalog"):
        load_catalog(write(tmp_path, payload))
