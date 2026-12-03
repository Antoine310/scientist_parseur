import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_if_chain_guards import local_masks, taken_value
from scripts.oracle_writer_if_chains_pr185 import PROBES
from scripts.run_writer_if_chains_pr185 import verify_observations


def test_local_coordinates_do_not_collapse_two_reads_of_one_signal():
    controls = [
        {"signal": "top.flag", "condition_ast_path": "/first", "required_value": 1},
        {"signal": "top.flag", "condition_ast_path": "/second", "required_value": 0},
    ]
    table = local_masks(controls)
    assert len(table) == 4
    assert [r["values_at_reads"] for r in table if r["path_admitted"]] == [[1, 0]]


def test_only_if_arms_can_be_interpreted_as_binary_guards():
    assert taken_value({"branch": "ifTrue"}) == 1
    assert taken_value({"branch": "ifFalse"}) == 0
    with pytest.raises(Unsupported, match="writer_if_chain_unproven_branch"):
        taken_value({"branch": "defaultCase"})


def test_same_next_state_does_not_hide_the_wrong_observable_control_effect():
    lines = ["CHAIN " + " ".join(map(str, p)) for p in PROBES]
    assert verify_observations("\n".join(lines))["side_effect_observations"] == 20
    oracle = list(PROBES[5])
    oracle[-3:-1] = [0, 1]
    lines[5] = "CHAIN " + " ".join(map(str, oracle))
    with pytest.raises(AssertionError):
        verify_observations("\n".join(lines))
