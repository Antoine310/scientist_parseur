import copy

import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.non_selection_fill_candidates import expand
from rtlprep.non_selection_inventory import CLASSIFICATION
from rtlprep.non_selection_residuals import reconcile


def assignment():
    left = {"kind": "NamedValue", "symbol": "1 target", "type": "logic[7:0]"}
    right = {"kind": "UnbasedUnsizedIntegerLiteral", "type": "logic[7:0]", "value": "8'd255"}
    return {"kind": "Assignment", "type": "logic[7:0]", "left": left, "right": right, "isNonBlocking": True}


def analyze(node):
    return expand(node, "AlwaysFF", lambda e: "m.target" if e["symbol"] == "1 target" else None,
                  {"m.target": "logic[7:0]"})


def test_fill_retains_rhs_value_and_nba_status():
    expected = analyze(assignment())
    assert expected["values_lsb_first"] == ["1"] * 8
    assert expected["target"]["bits_lsb_first"] == list(range(8))
    assert expected["nonblocking"] is True
    assert expected["guard_feasibility"] == "not_proven"


@pytest.mark.parametrize("part, changes, reason", [
    ("right", {"value": "8'bx"}, "not_uniform_binary_fill"),
    ("right", {"value": "8'b10101010"}, "not_uniform_binary_fill"),
    ("right", {"value": "7'd127"}, "unproven_state_literal"),
    ("right", {"constant": "8'd0"}, "fill_constant_tag_disagreement"),
    ("right", {"kind": "Conversion"}, "not_direct_fill_literal"),
    ("left", {"type": "logic[1:0][3:0]"}, "unsupported_fill_type"),
    ("left", {"symbol": "2 target"}, "unproven_exact_signal_identity_or_type"),
    ("left", {"kind": "MemberAccess"}, "not_named_fill_target"),
    ("left", {"type": "logic"}, "unsupported_fill_assignment"),
])
def test_fill_refuses_unsupported_rhs_or_destination(part, changes, reason):
    node = assignment()
    node[part].update(changes)
    with pytest.raises(Unsupported, match=reason):
        analyze(node)


def population():
    rows = [{"ast_path": "/a", "census_row_sha256": "a", "conversions": [],
             "non_conversion_kind": "NamedValue"},
            {"ast_path": "/b", "census_row_sha256": "b", "conversions": [{}],
             "non_conversion_kind": "IntegerLiteral"}]
    inventory = {"schema_version": 1, "scope": CLASSIFICATION, "historical_graph_promoted": False,
                 "items": rows, "counts": {"sites": 2}}
    report = {"schema_version": 1, "historical_graph_promoted": False,
              "items": [{**rows[0], "candidate": {}}, {**rows[1], "reason": "unproven"}]}
    return inventory, report


def test_difference_retains_refused_receipt_only():
    inventory, report = population()
    result = reconcile(inventory, {"example": report})
    assert result["items"] == inventory["items"][1:]
    assert result["counts"]["remaining_by_conversion_depth"] == {"1": 1}
    assert result["counts"]["admitted_by_contract"] == {"example": 1}


def test_difference_rejects_repeated_admission():
    inventory, report = population()
    with pytest.raises(ValueError, match="overlapping admission"):
        reconcile(inventory, {"one": report, "two": report})


@pytest.mark.parametrize("change", [{"ast_path": "/absent"}, {"census_row_sha256": "foreign"}])
def test_difference_rejects_unbound_receipts(change):
    inventory, report = population()
    report = copy.deepcopy(report)
    report["items"][0].update(change)
    with pytest.raises(ValueError, match="occurrence mismatch"):
        reconcile(inventory, {"example": report})
