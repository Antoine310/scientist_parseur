from copy import deepcopy

import pytest

from rtlprep.register_event_correspondence import reconcile

REGISTER = {"items": [{
    "status": "modeled", "sampling": "rhs_before_nba_update", "target": "q", "sampled_source": "d", "width": 3,
    "reset_value": {"value": 0}, "events": [{"edge": "NegEdge", "signal": "rst"}, {"edge": "PosEdge", "signal": "clk"}],
    "reset_assignment_ast_path": "/reset", "sample_assignment_ast_path": "/sample",
}]}
MODEL = {"target": "d", "case_selector": "q", "selector_value": 1, "items": [
    {"probe": "early", "status": "modeled", "values": {"step": 0}, "trace": [{"ast_path": "/early", "enum_value": 3}]},
    {"probe": "late", "status": "modeled", "values": {"step": 1}, "trace": [{"ast_path": "/late", "enum_value": 3}]},
]}


def sample(label="early", readings=None):
    return {"sample": 0, "probe": label, "readings": {"step": 0} if readings is None else readings,
            "before": {"clk": 0, "reset_n": 1, "q": 1, "d": 3},
            "after": {"clk": 1, "reset_n": 1, "q": 3, "d": 2}}


def test_same_value_keeps_distinct_modeled_last_writer():
    result = reconcile(MODEL, REGISTER, [sample(), {**sample("late", {"step": 1}), "sample": 1}])
    assert [row["post_q"] for row in result["items"]] == [3, 3]
    assert [row["writer_model"]["modeled_final_writer_ast_path"] for row in result["items"]] == ["/early", "/late"]
    assert result["writer_sequence_observed"] is False


def test_hold_and_reset_are_not_writer_samples():
    hold = sample()
    hold["after"].update(clk=0, q=1)
    reset = sample()
    reset["after"].update(clk=0, reset_n=0, q=0)
    active_reset_hold = deepcopy(reset)
    active_reset_hold["before"].update(reset_n=0, q=0)
    rows = reconcile(MODEL, REGISTER, [hold, reset, active_reset_hold])["items"]
    assert [row["event"] for row in rows] == ["hold", "reset", "hold"]
    assert rows[1]["reset_assignment_ast_path"] == "/reset"
    assert all("writer_model" not in row for row in rows)
    assert "reset_assignment_ast_path" not in rows[2]


def test_simultaneous_events_inconsistent_value_and_changed_premise_are_distinct():
    coincident = sample()
    coincident["after"]["reset_n"] = 0
    assert reconcile(MODEL, REGISTER, [coincident])["items"][0]["reason"] == "clock_reset_coincidence"
    wrong = sample()
    wrong["after"]["q"] = 2
    with pytest.raises(ValueError, match="observation_disagrees"):
        reconcile(MODEL, REGISTER, [wrong])
    rejected = reconcile(MODEL, REGISTER, [sample(readings={"step": 1})])["items"][0]
    assert rejected["status"] == "matched_value"
    assert rejected["writer_model"]["reason"] == "read_value_disagreement"
