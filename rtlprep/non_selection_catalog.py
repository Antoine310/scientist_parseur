"""A provenance-preserving projection of disjoint local non-selection reports."""
from collections import defaultdict

from .non_selection_residuals import reconcile


def build_catalog(inventory, reports):
    reports = dict(sorted(reports.items()))
    partition = reconcile(inventory, reports)
    admissions = {}
    refusals = defaultdict(list)
    for contract, report in reports.items():
        for row in report["items"]:
            path = row["ast_path"]
            if "candidate" in row:
                admissions[path] = contract
            else:
                refusals[path].append({"contract": contract, "reason": row["reason"]})

    rows = [{**receipt, "admission": admissions.get(receipt["ast_path"]),
             "refusals": refusals.get(receipt["ast_path"], [])}
            for receipt in sorted(inventory["items"], key=lambda row: row["ast_path"])]
    unresolved = [r for r in rows if r["admission"] is None]
    with_refusal = sum(bool(row["refusals"]) for row in unresolved)
    return {
        "schema_version": 1,
        "scope": "non_selection_local_contract_catalog",
        "counts": {**partition["counts"], "remaining_with_refusal": with_refusal,
                   "remaining_without_refusal": len(unresolved) - with_refusal,
                   "refusal_events": sum(len(row["refusals"]) for row in rows)},
        "items": rows,
        "historical_graph_promoted": False,
        "new_historical_edges": 0,
        "functional_influence": "not_proven",
        "design_coverage": "not_measured",
    }
