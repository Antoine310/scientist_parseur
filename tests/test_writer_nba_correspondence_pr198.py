import pytest

from rtlprep.writer_nba_correspondence import correlate
from scripts.run_writer_nba_pr198 import observe


@pytest.fixture
def reports():
    model = {"target": "m.d", "case_selector": "m.q", "selector_value": 5, "items": [
        {"probe": "fence", "status": "modeled", "values": {"m.select": 1},
         "trace": [{"ast_path": "/d", "enum_value": 8}]},
    ]}
    register = {"items": [{"status": "modeled", "sampled_source": "m.d", "target": "m.q",
                          "sampling": "rhs_before_nba_update", "sample_assignment_ast_path": "/q"}]}
    return model, register


def test_joint_receipt_keeps_model_and_sample_paths(reports):
    sample = {"sample": 0, "probe": "fence", "reset_n": 1, "pre_q": 5, "pre_d": 8, "post_q": 8,
              "readings": {"m.select": 1}}
    row, = correlate(*reports, [sample])["items"]
    assert row == {"sample": 0, "probe": "fence", "status": "matched",
                   "modeled_final_writer_ast_path": "/d", "sample_nba_ast_path": "/q",
                   "pre_d": 8, "post_q": 8, "matched_readings": 1}
    with pytest.raises(ValueError, match="observed_register_value_differs_from_model"):
        correlate(*reports, [{**sample, "post_q": 5}])
    reports[1]["items"][0]["sampled_source"] = "elsewhere.d"
    with pytest.raises(ValueError, match="unrelated_writer_and_register_endpoints"):
        correlate(*reports, [sample])


@pytest.mark.parametrize(("changes", "reason"), [
    ({"reset_n": 0}, "reset_or_selector_outside_sample_domain"),
    ({"pre_q": 6}, "reset_or_selector_outside_sample_domain"),
    ({"readings": {"other.select": 1}}, "incomplete_exact_read_bindings"),
    ({"readings": {"m.select": 0}}, "read_value_disagreement"),
])
def test_matching_state_values_do_not_override_refusals(reports, changes, reason):
    sample = {"sample": 0, "probe": "fence", "reset_n": 1, "pre_q": 5, "pre_d": 8, "post_q": 8,
              "readings": {"m.select": 1}}
    row, = correlate(*reports, [{**sample, **changes}])["items"]
    assert row["reason"] == reason and row["status"] == "outside_contract"


def test_log_rejects_nonbinary_or_reordered_samples():
    lines = [f"WRITER_NBA {i} 1 5 5 5 {'0' * 26}" for i in range(6)]
    assert len(observe("\n".join(lines))["samples"]) == 6
    with pytest.raises(AssertionError):
        observe("\n".join([lines[0][:-1] + "X", *lines[1:]]))
    with pytest.raises(AssertionError):
        observe("\n".join(reversed(lines)))
