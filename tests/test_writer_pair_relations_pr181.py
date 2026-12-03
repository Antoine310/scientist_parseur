import pytest

from rtlprep.writer_pair_relations import audit_writer_pairs, classify_pair


def writer(path, root="/process", controls=()):
    return {"ast_path": path, "ancestry": {"process_ast_path": root, "controls": list(controls)}}


def test_different_case_items_are_classified_by_exact_construct():
    first = writer("/a", controls=[{"ast_path": "/case", "kind": "Case", "branch": "items", "item_index": 0}])
    second = writer("/b", controls=[{"ast_path": "/case", "kind": "Case", "branch": "items", "item_index": 1}])
    assert classify_pair({}, first, second) == ("different_branches_of_same_construct", "/case")


def test_first_divergent_statement_list_indices_determine_conditional_order():
    first, second = writer("/body/list/12/expr"), writer("/body/list/2/expr")
    ast = {"body": {"kind": "List"}}
    assert classify_pair(ast, first, second) == ("ordered_statement_list_if_both_execute", second["ast_path"])


def test_refused_ancestry_and_cross_process_order_stay_open():
    a, b = writer("/a"), writer("/b", root="/other")
    assert classify_pair({}, a, b) == ("different_process", None)
    assert classify_pair({}, a, {"ast_path": "/b"}) == ("syntax_order_unresolved", None)


def test_audit_rejects_duplicate_sites():
    a = writer("/a")
    source = {"scope": "enum_mux_targets_observed_direct_writers", "historical_graph_promoted": False,
              "targets": [{"target": "top.y", "observed_direct_sites": [a, a]}]}
    with pytest.raises(ValueError, match="duplicate writer"):
        audit_writer_pairs({}, source)


def test_empty_and_single_site_targets_do_not_invent_pairs():
    source = {"scope": "enum_mux_targets_observed_direct_writers", "historical_graph_promoted": False,
              "targets": [{"target": "top.y", "observed_direct_sites": [writer("/a")]}]}
    result = audit_writer_pairs({}, source)
    assert result["pair_count"] == 0
    assert result["priority"] == "not_proven"
