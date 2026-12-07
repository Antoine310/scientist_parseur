import pytest

from rtlprep.writer_decode_guards import solve_controls
from scripts.oracle_writer_decode_guards_pr192 import PROBES, expected
from scripts.run_writer_decode_guards_pr192 import verify_observations


def model(names, outputs):
    return {"inputs": [{"signal": name} for name in names], "output_by_input_mask": outputs}


def test_join_counts_unconstrained_axes_and_requires_consistent_shared_reads():
    conjunction = model(["a", "b"], "0001")
    a_only = model(["a"], "01")
    assert solve_controls([(conjunction, 1), (a_only, 0)], ["a", "b", "c"]) == (0, None)
    count, sample = solve_controls([(conjunction, 1), (a_only, 1)], ["a", "b", "c"])
    assert count == 2 and sample == {"a": 1, "b": 1, "c": 0}


def test_oracle_retains_later_guard_exclusions_and_valid_witnesses():
    counts, witnesses = expected()
    assert sum(counts.values()) == 846 and len(witnesses) == 18
    assert (562, 701) not in witnesses and (601, 701) not in witnesses
    assert witnesses[589, 701]["debug_single_step_i"] == 1


def test_observation_rejects_missing_override_on_fence():
    rows = ["DECODE_GUARD " + " ".join(map(str, r)) for r in PROBES]
    assert verify_observations("\n".join(rows))["next_state_checks"] == 12
    rows[5] = rows[5].replace("13 0", "8 0")
    with pytest.raises(AssertionError):
        verify_observations("\n".join(rows))
