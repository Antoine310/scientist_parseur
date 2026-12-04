import pytest

from rtlprep.writer_pair_catalog import ORDERED, STAGES, build_writer_pair_catalog


def example():
    row = {"first_ast_path": "/a", "second_ast_path": "/b",
           "relation": ORDERED, "evidence_ast_path": "/b"}
    syntax = {"scope": "observed_writer_pair_syntax", "pair_count": 1,
              "targets": [{"target": "top.y", "pairs": [row]}],
              "historical_graph_promoted": False, "new_historical_edges": 0}
    stages = {n: {"scope": scope, "items": [], "historical_graph_promoted": False,
                  "new_historical_edges": 0} for n, scope in STAGES.items()}
    site = {"target": "top.y", "early_ast_path": "/b", "later_ast_path": "/a"}
    stages[182]["items"] = [{**site, "reason": "first_reason"}]
    stages[183]["items"] = [{**site, "reason": "second_reason"}]
    stages[184]["items"] = [{**site, "status": "excluded_for_exact_elaboration", "blockers": ["/guard"]}]
    return syntax, stages, site


def test_catalog_retains_previous_refusals_with_exact_terminal_status():
    syntax, stages, _ = example()
    result = build_writer_pair_catalog(syntax, stages)
    item, = result["items"]
    assert item["first_ast_path"] == "/a" and item["evidence_ast_path"] == "/b"
    assert item["semantic_status"] == "excluded_exact_elaboration"
    assert [r["reason"] for r in item["semantic_receipts"][:-1]] == ["first_reason", "second_reason"]
    assert item["semantic_receipts"][-1] == {"contract": 184, "item_index": 0, "status": "excluded_exact_elaboration"}


@pytest.mark.parametrize("mutant", ["missing", "duplicate", "already_resolved"])
def test_census_drift_or_double_counting_is_rejected(mutant):
    syntax, stages, site = example()
    if mutant == "missing":
        stages[183]["items"].clear()
    elif mutant == "duplicate":
        stages[182]["items"] *= 2
    else:
        stages[185]["items"] = [{**site, "candidate": {}}]
    with pytest.raises(ValueError, match="prior unresolved|duplicate or out-of-scope"):
        build_writer_pair_catalog(syntax, stages)


def test_branch_relation_stays_structural():
    syntax, stages, _ = example()
    pair = syntax["targets"][0]["pairs"][0]
    pair.update(relation="different_branches_of_same_construct", evidence_ast_path="/case")
    for report in stages.values():
        report["items"].clear()
    catalog = build_writer_pair_catalog(syntax, stages)
    item, = catalog["items"]
    assert item["semantic_status"] == "not_evaluated_for_this_syntax"
    assert item["semantic_receipts"] == [] and catalog["cpu_reachability"] == "not_proven"


def test_refresh_does_not_mutate_prior_receipts_and_requires_exact_residual():
    from rtlprep.writer_pair_catalog import refresh_writer_pair_catalog

    syntax, stages, site = example()
    stages[184]["items"] = [{**site, "status": "unresolved", "blockers": []}]
    stages[185]["items"] = [{**site, "reason": "fifth"}]
    stages[186]["items"] = [{**site, "reason": "sixth"}]
    old = build_writer_pair_catalog(syntax, stages)
    new_evidence = {"scope": "observed_writer_nested_scalar_dispatch",
                    "items": [{**site, "candidate": {}}],
                    "new_historical_edges": 0, "historical_graph_promoted": False}
    new = refresh_writer_pair_catalog(old, new_evidence)
    assert old["items"][0]["semantic_receipts"][-1]["contract"] == 186
    assert old["semantic_counts"] == {"unresolved": 1}
    assert new["items"][0]["semantic_receipts"][-1]["contract"] == 189
    assert new["semantic_counts"] == {"qualified_local": 1}
    with pytest.raises(ValueError, match="duplicate or out-of-scope pair"):
        refresh_writer_pair_catalog(new, new_evidence)
