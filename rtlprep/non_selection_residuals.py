"""Reconcile local admissions against one non-selection census."""

from collections import Counter

from .capture_audit import MAX_SITES
from .non_selection_inventory import CLASSIFICATION


def reconcile(inventory, reports):
    if (inventory["scope"] != CLASSIFICATION or inventory["schema_version"] != 1
            or inventory["historical_graph_promoted"] is not False):
        raise ValueError("invalid non-selection inventory")
    items = inventory["items"]
    base = {row["ast_path"]: row for row in items}
    if len(base) != len(items) or len(base) != inventory["counts"]["sites"] or len(base) > MAX_SITES:
        raise ValueError("invalid non-selection population")

    admitted = {}
    counts = {}
    for family, report in reports.items():
        if report["schema_version"] != 1 or report["historical_graph_promoted"] is not False:
            raise ValueError(f"invalid local report {family}")
        seen = set()
        for row in report["items"]:
            path = row["ast_path"]
            receipt = {key: value for key, value in row.items() if key not in ("candidate", "reason")}
            if path in seen or receipt != base.get(path):
                raise ValueError(f"occurrence mismatch in {family}: {path}")
            seen.add(path)
            if "candidate" in row:
                if "reason" in row or not isinstance(row["candidate"], dict) or path in admitted:
                    raise ValueError(f"invalid or overlapping admission in {family}: {path}")
                admitted[path] = family
            elif not row.get("reason"):
                raise ValueError(f"missing local verdict in {family}: {path}")
        counts[family] = sum(owner == family for owner in admitted.values())

    remaining = [base[path] for path in sorted(base.keys() - admitted.keys())]
    return {
        "schema_version": 1,
        "scope": "non_selection_residual_after_local_admissions",
        "historical_graph_promoted": False,
        "functional_influence": "not_proven",
        "design_coverage": "not_measured",
        "counts": {"population": len(base), "remaining": len(remaining), "admitted": len(admitted),
                   "admitted_by_contract": counts,
                   "remaining_by_kind": dict(Counter(row["non_conversion_kind"] for row in remaining)),
                   "remaining_by_conversion_depth": dict(Counter(str(len(row["conversions"]))
                                                               for row in remaining))},
        "items": remaining,
    }
