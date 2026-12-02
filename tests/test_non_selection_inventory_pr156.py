from copy import deepcopy

import pytest

from rtlprep.non_selection_inventory import CLASSIFICATION, MAX_CONVERSIONS, classify, describe_rhs


def fixture():
    inner = {"kind": "BinaryOp", "op": "Add", "type": "logic[7:0]"}
    rhs = {"kind": "Conversion", "type": "logic[31:0]", "operand": inner}
    row = {
        "ast_path": "/items/0", "instance": "top", "source": {"file": "fixture.sv", "line": 2},
        "context": "AlwaysComb", "lhs_kind": "NamedValue", "rhs_kind": "Conversion",
        "classification": CLASSIFICATION, "historical_status": "selection_gate_negative",
        "flat_assignment_id": None, "selections": [], "call_argument_selection": False,
    }
    census = {"historical_replay_exact": True, "complete_within_scope": True,
              "items": [row], "counts": {"classification": {CLASSIFICATION: 1}}}
    ast = {"items": [{"kind": "Assignment", "left": {"kind": "NamedValue"}, "right": rhs}]}
    return ast, census


def test_classification_preserves_conversion_syntax_and_inputs():
    values = fixture()
    previous = deepcopy(values)
    report = classify(*values)
    item = report["items"][0]
    assert values == previous
    assert report["counts"]["rhs_kind"] == {"Conversion": 1}
    assert report["counts"]["non_conversion_kind"] == {"BinaryOp": 1}
    assert report["counts"]["conversion_depth"] == {"1": 1}
    assert item["non_conversion_operator"] == "Add"
    assert item["non_conversion_ast_path"] == "/items/0/right/operand"
    assert item["conversions"] == [{"ast_path": "/items/0/right", "serialized_type": "logic[31:0]"}]


@pytest.mark.parametrize("patch, message", [
    (lambda a, c: c.update(complete_within_scope=False), "complete historical replay"),
    (lambda a, c: c["counts"]["classification"].update({CLASSIFICATION: 2}), "population disagreement"),
    (lambda a, c: c["items"][0].update(flat_assignment_id=1), "invalid non-selection source receipt"),
    (lambda a, c: c["items"][0].update(selections=[{"kind": "ElementSelect"}]), "invalid non-selection source receipt"),
    (lambda a, c: c["items"][0].update(rhs_kind="NamedValue"), "AST occurrence disagreement"),
    (lambda a, c: a["items"][0]["right"].pop("operand"), "invalid non-selection RHS shape"),
])
def test_rejects_mismatched_census_and_shape(patch, message):
    ast, census = fixture()
    patch(ast, census)
    with pytest.raises(ValueError, match=message):
        classify(ast, census)


def test_conversion_depth_boundary():
    rhs = {"kind": "NamedValue"}
    for _ in range(MAX_CONVERSIONS):
        rhs = {"kind": "Conversion", "type": "logic", "operand": rhs}
    assert len(describe_rhs(rhs, "/rhs")["conversions"]) == MAX_CONVERSIONS
    with pytest.raises(ValueError, match="depth budget"):
        describe_rhs({"kind": "Conversion", "type": "logic", "operand": rhs}, "/rhs")
