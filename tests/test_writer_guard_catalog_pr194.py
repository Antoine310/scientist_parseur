import pytest

from rtlprep.writer_pair_guard_evidence import PREMISES, attach_guard_evidence
from rtlprep.writer_pair_query import query_pair_catalog, validate_model_receipt


def example():
    row = {"semantic_status": "unresolved", "target": "top.y",
           "first_ast_path": "/design/members/0", "second_ast_path": "/design/members/1",
           "relation": "ordered_statement_list_if_both_execute", "evidence_ast_path": "/design/members/0"}
    receipt = {"target": "top.y", "early_ast_path": "/design/members/0", "later_ast_path": "/design/members/1",
               "status": "incompatible_under_premises", "guard_valuations": 0}
    limits = {"new_historical_edges": 0, "historical_graph_promoted": False}
    catalog = {"schema_version": 1, "scope": "observed_writer_pair_evidence_catalog", "items": [row],
               "semantic_counts": {"unresolved": 1}, **limits}
    composed = {"scope": "ordered_writer_composed_decode_guards", "premises": list(PREMISES),
                "items": [receipt], **limits}
    initial = {"scope": "ordered_writer_decode_initial_conditions", "items": [],
               "premises": [*PREMISES, "guards_modeled_up_to_later_write_only"], **limits}
    return catalog, composed, initial


def test_conditional_incompatibility_keeps_the_pair_unresolved():
    catalog, composed, initial = example()
    updated = attach_guard_evidence(catalog, composed, initial)
    assert updated["semantic_counts"] == {"unresolved": 1}
    assert updated["guard_counts"] == {"incompatible_under_premises": 1}
    assert updated["items"][0]["semantic_status"] == "unresolved"
    assert "guard_evidence" not in catalog["items"][0]
    validate_model_receipt(updated["items"][0]["guard_evidence"])


def test_no_guard_filter_on_an_edition_without_model_evidence():
    catalog, _, _ = example()
    with pytest.raises(ValueError, match="guard evidence not available"):
        query_pair_catalog(catalog, guard_status="model_witness")


def test_unknown_premises_and_inconsistent_disposition_are_rejected():
    catalog, composed, initial = example()
    composed["items"][0]["guard_valuations"] = 1
    with pytest.raises(ValueError, match="invalid model verdict"):
        attach_guard_evidence(catalog, composed, initial)
    composed["premises"].pop()
    with pytest.raises(ValueError, match="unexpected guard evidence scope"):
        attach_guard_evidence(catalog, composed, initial)
