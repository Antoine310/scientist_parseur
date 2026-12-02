from copy import deepcopy

import pytest

from rtlprep.omitted_target_reconciliation import reconcile_refused_targets


def fixture():
    def row(path, context):
        return {"ast_path": path, "context": context, "instance": "top",
                "source": {"file": "fixture.sv", "line": 1}, "historical_flat_assignment_id": None}

    member, generate = row("/member", "AlwaysComb"), row("/generate", "AlwaysFF")
    omissions = [{"classification": "unsupported_target", "status": "target_still_refused", "family": name, **r}
                 for name, r in (("member_target", member), ("named_target", generate))]
    member = {**member, "field": "field", "exact_target": "top.target", "occurrence_ordinal": 0,
              "existing_member_record_ids": ["pr80:edges:0"], "member_channel_status": "existing_position_evidence",
              "existing_typed_positions": [{"record_id": "pr80:edges:0"}],
              "reason": "member_access_outside_legacy_target_gate"}
    generate = {**generate, "exact_target": "top.gen.trigger", "occurrence_ordinal": 1}
    old_generate = {**generate, "existing_typed_positions": [], "reason": "generate_scoped_target_outside_legacy_flat_gate"}
    new_generate = {**generate, "coverage": "scoped_fixed_nba_candidates", "records": [{"relation": "candidate"}]}
    base = {"schema_version": 1, "historical_graph_promoted": False, "new_historical_edges": 0,
            "historical_replay_exact": True}
    targets = {**base, "items": [member, old_generate], "counts": {"new_edges": 0, "new_records": 0}}
    generated = {**base, "items": [new_generate], "other_targets": [deepcopy(member)]}
    return {**base, "items": omissions}, targets, generated


def test_reconciliation_preserves_native_payloads_and_inputs():
    inputs = fixture()
    before = deepcopy(inputs)
    report = reconcile_refused_targets(*inputs)
    assert inputs == before and report["new_records"] == 0
    assert report["counts"] == {"sites": 2, "member_sites": 1, "member_positions": 1,
                                "generated_sites": 1, "generated_positions": 1}
    first, second = report["items"]
    assert first["native_evidence"]["positions"] == inputs[1]["items"][0]["existing_typed_positions"]
    assert second["native_evidence"]["positions"] == inputs[2]["items"][0]["records"]


@pytest.mark.parametrize("change, reason", [
    (lambda x: x[0]["items"][0].update(instance="other"), "target_occurrence_identity_disagreement"),
    (lambda x: x[0]["items"][0].update(historical_flat_assignment_id=0), "unexpected_historical_flat_identity"),
    (lambda x: x[0]["items"].pop(), "target_population_disagreement"),
    (lambda x: x[1]["items"].append(x[1]["items"][0]), "duplicate_target_occurrence"),
    (lambda x: x[2]["other_targets"][0].update(field="wrong"), "member_target_provenance_disagreement"),
    (lambda x: x[2]["items"][0].update(occurrence_ordinal=9), "unproven_generated_position_evidence"),
    (lambda x: x[2]["items"][0].update(records=[]), "unproven_generated_position_evidence"),
    (lambda x: x[2].update(historical_replay_exact=False), "unproven_historical_replay"),
])
def test_rejects_mismatched_native_evidence(change, reason):
    inputs = fixture()
    change(inputs)
    with pytest.raises(ValueError, match=reason):
        reconcile_refused_targets(*inputs)
