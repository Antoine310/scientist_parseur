import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.writer_composed_if_guards import projection
from scripts.oracle_writer_composed_if_pr186 import inner_truth, INNER_NAMES, physical_observations
from scripts.run_writer_composed_if_pr186 import verify_observations


def leaf(name):
    return {"kind": "NamedValue", "type": "logic", "symbol": name}


def test_precedence_in_composed_condition_table():
    names = {n: "logic" for n in ("a", "b", "c")}
    conjunction = {"kind": "BinaryOp", "op": "BinaryAnd", "type": "logic", "left": leaf("a"), "right": leaf("b")}
    disjunction = {"kind": "BinaryOp", "op": "BinaryOr", "type": "logic", "left": conjunction, "right": leaf("c")}
    assert projection(disjunction, lambda node: node["symbol"], names)["output_by_input_mask"] == "00011111"
    disjunction["right"] = {**leaf("c"), "constant": "1'b0"}
    with pytest.raises(Unsupported, match="constant_tag_outside_dynamic_scope"):
        projection(disjunction, lambda node: node["symbol"], names)


def test_exact_false_family():
    full = [{name: (mask >> i) & 1 for i, name in enumerate(INNER_NAMES)} for mask in range(64)]
    assert sum(map(inner_truth, full)) == 61


def test_observation_rejects_an_error_priority_mutant():
    rows = list(physical_observations())
    lines = ["COMPOSED " + " ".join(map(str, r)) for r in rows]
    assert verify_observations("\n".join(lines))["next_state_checks"] == 128
    altered = [*rows[3][:-1], 11]
    lines[3] = "COMPOSED " + " ".join(map(str, altered))
    with pytest.raises(AssertionError):
        verify_observations("\n".join(lines))
