import json

import pytest

from rtlprep.census_query import INPUTS, file_sha
from rtlprep.mcp_data import ReadOnlyRtl
from rtlprep.writer_pair_catalog import ORDERED, STAGES
from rtlprep.writer_pair_query import load_pair_catalog, query_pair_catalog


@pytest.fixture
def example(tmp_path):
    p = tmp_path / "core.writer-pair-catalog.json"
    summary = tmp_path / "summary.json"
    row = {
        "target": "top.y", "first_ast_path": "/design/members/0/body/a", "second_ast_path": "/design/members/0/body/b",
        "relation": ORDERED, "evidence_ast_path": "/design/members/0/body/a", "semantic_status": "qualified_local",
        "syntax_receipt": {"contract": 181, "target_index": 0, "pair_index": 0},
        "semantic_receipts": [{"contract": 182, "item_index": 0, "status": "qualified_local"}],
    }
    report = {
        "scope": "observed_writer_pair_evidence_catalog", "schema_version": 1,
        "pair_count": 1, "semantic_counts": {"qualified_local": 1}, "items": [row],
        "new_historical_edges": 0, "historical_graph_promoted": False,
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
    }
    p.write_text(json.dumps(report))
    entry = {
        "detail_file": p.name, "detail_sha256": file_sha(p), "pair_count": 1,
        "semantic_counts": report["semantic_counts"], "input_sha256": {k: "a" * 64 for k in INPUTS},
        "pr178_detail_sha256": "b" * 64, "pr181_detail_sha256": "c" * 64,
        "semantic_detail_sha256": {str(n): "c" * 64 for n in STAGES},
    }
    summary.write_text(json.dumps({"status": "passed", "cases": {"core": entry}}))
    return p, summary, report, entry


def test_query_matches_either_site_and_preserves_receipts(example):
    path, _, _, _ = example
    catalog = load_pair_catalog(path)
    a = query_pair_catalog(catalog, ast_path="/design/members/0/body/a")
    b = query_pair_catalog(catalog, ast_path="/design/members/0/body/b", target="top.y", status="qualified_local")
    assert a == b and a["total"] == 1 and a["next_offset"] is None
    b["items"][0]["semantic_receipts"].clear()
    assert query_pair_catalog(catalog, ast_path="/design/members/0/body/a") == a
    assert ReadOnlyRtl(writer_pair_catalog_file=path).writer_pairs(ast_path="/design/members/0/body/b") == a


def test_summary_digest_rejects_replaced_catalog(example):
    path, _, _, _ = example
    path.write_text("{}")
    with pytest.raises(ValueError, match="bytes differ"):
        load_pair_catalog(path)


def test_wrong_sibling_provenance_is_rejected_even_with_matching_digest(example):
    path, summary, report, entry = example
    report["items"][0]["semantic_receipts"][0]["contract"] = 186
    path.write_text(json.dumps(report))
    entry["detail_sha256"] = file_sha(path)
    summary.write_text(json.dumps({"status": "passed", "cases": {"core": entry}}))
    with pytest.raises(ValueError, match="invalid semantic receipt"):
        load_pair_catalog(path)


@pytest.mark.parametrize("query", [{"limit": 101}, {"offset": -1}, {"ast_path": "a"}, {"status": "absent"}])
def test_query_rejects_invalid_filters(example, query):
    with pytest.raises(ValueError):
        query_pair_catalog(load_pair_catalog(example[0]), **query)
