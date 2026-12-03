import pytest

from rtlprep.non_selection_catalog import build_catalog
from rtlprep.non_selection_inventory import CLASSIFICATION


def inventory():
    def row(path, label):
        return {"ast_path": path, "census_row_sha256": path, "conversions": [],
                "non_conversion_kind": label, "instance": "top"}

    members = [row("/0", "NamedValue"), row("/1", "IntegerLiteral"), row("/2", "ConditionalOp")]
    data = {"schema_version": 1, "scope": CLASSIFICATION, "historical_graph_promoted": False,
            "items": members, "counts": {"sites": 3}}
    a, b, _ = members
    reports = {
        "early": {"schema_version": 1, "historical_graph_promoted": False,
                  "items": [{**a, "reason": "first_refusal"}, {**b, "reason": "unresolved_literal"}]},
        "later": {"schema_version": 1, "historical_graph_promoted": False, "items": [{**a, "candidate": {}}]},
    }
    return data, reports


def test_admission_preserves_predecessor_refusal_and_never_promotes_history():
    source, reports = inventory()
    result = build_catalog(source, reports)
    first, second, third = result["items"]
    assert first["admission"] == "later" and first["refusals"] == [{"contract": "early", "reason": "first_refusal"}]
    assert second["admission"] is None and second["refusals"]
    assert third["admission"] is None and third["refusals"] == []
    assert result["counts"]["remaining_with_refusal"] == result["counts"]["remaining_without_refusal"] == 1
    assert result["counts"]["admitted"] == 1 and result["counts"]["refusal_events"] == 2
    assert result["new_historical_edges"] == 0
    assert all("admission" not in row for row in source["items"])


def test_overlapping_admissions_fail_instead_of_overwriting():
    source, reports = inventory()
    reports["collision"] = reports["later"]
    with pytest.raises(ValueError, match="overlapping admission"):
        build_catalog(source, reports)


def test_corrupt_or_unrelated_receipts_are_rejected():
    source, reports = inventory()
    reports["later"]["items"][0]["census_row_sha256"] = "foreign"
    with pytest.raises(ValueError, match="occurrence mismatch"):
        build_catalog(source, reports)


def test_order_of_reports_does_not_change_the_catalog():
    source, reports = inventory()
    assert build_catalog(source, reports) == build_catalog(source, dict(reversed(list(reports.items()))))
