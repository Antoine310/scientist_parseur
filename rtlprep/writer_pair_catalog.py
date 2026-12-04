"""Reconcile writer-pair syntax with a chain of local control verdicts."""
from collections import Counter
from copy import deepcopy

from .writer_pair_relations import MAX_PAIRS


ORDERED = "ordered_statement_list_if_both_execute"
STAGES = {
    182: "observed_writer_binary_case_guards",
    183: "observed_writer_binary_nested_if_guards",
    184: "observed_writer_instance_parameter_guards",
    185: "observed_writer_short_scalar_if_chains",
    186: "observed_writer_composed_if_chains",
}

NESTED_STAGE = 189
NESTED_SCOPE = "observed_writer_nested_scalar_dispatch"


def outcome(stage, receipt):
    if stage == 184:
        status = receipt["status"]
        if status == "excluded_for_exact_elaboration" and receipt["blockers"]:
            return "excluded_exact_elaboration", None
        if status == "unresolved" and not receipt["blockers"]:
            return "unresolved", "no_exact_parameter_blocker"
    elif ("reason" in receipt) != ("candidate" in receipt):
        if "candidate" in receipt:
            return "qualified_local", None
        return "unresolved", receipt["reason"]
    raise ValueError(f"invalid pair receipt in contract {stage}")


def unresolved_key(row):
    early = row["evidence_ast_path"]
    first, second = row["first_ast_path"], row["second_ast_path"]
    if row["relation"] != ORDERED or early not in (first, second):
        raise ValueError("invalid statement order evidence")
    return row["target"], early, second if early == first else first


def apply_stage(unresolved, stage, scope, report):
    if (report.get("scope") != scope or report.get("historical_graph_promoted") is not False
            or report.get("new_historical_edges") != 0):
        raise ValueError(f"unexpected writer-pair scope in contract {stage}")
    carry = {}
    for index, result in enumerate(report["items"]):
        key = result["target"], result["early_ast_path"], result["later_ast_path"]
        row = unresolved.pop(key, None)
        if row is None:
            raise ValueError(f"duplicate or out-of-scope pair in contract {stage}")
        status, reason = outcome(stage, result)
        evidence = {"contract": stage, "item_index": index, "status": status}
        if status == "unresolved":
            evidence["reason"] = reason
            carry[key] = row
        row["semantic_receipts"].append(evidence)
        row["semantic_status"] = status
    if unresolved:
        raise ValueError(f"missing prior unresolved pairs in contract {stage}")
    return carry


def build_writer_pair_catalog(structural, stages):
    if structural.get("scope") != "observed_writer_pair_syntax" or set(stages) != set(STAGES):
        raise ValueError("unexpected writer-pair input scope")
    if structural.get("historical_graph_promoted") is not False or structural.get("new_historical_edges") != 0:
        raise ValueError("writer-pair source indicates historical promotion")
    rows, unresolved, known = [], {}, set()
    for group_index, group in enumerate(structural["targets"]):
        target = group["target"]
        for pair_index, pair in enumerate(group["pairs"]):
            first, second = pair["first_ast_path"], pair["second_ast_path"]
            key = target, first, second
            if first >= second or key in known:
                raise ValueError("duplicate or noncanonical structural pair")
            known.add(key)
            row = {
                "target": target, **pair, "semantic_status": "not_evaluated_for_this_syntax",
                "syntax_receipt": {"contract": 181, "target_index": group_index, "pair_index": pair_index},
                "semantic_receipts": [],
            }
            if pair["relation"] == ORDERED:
                row["semantic_status"] = "unresolved"
                unresolved[unresolved_key(row)] = row
            rows.append(row)
            if len(rows) > MAX_PAIRS:
                raise ValueError("writer pair budget")
    if len(rows) != structural["pair_count"]:
        raise ValueError("structural pair count disagreement")
    for stage, scope in STAGES.items():
        unresolved = apply_stage(unresolved, stage, scope, stages[stage])
    return {
        "scope": "observed_writer_pair_evidence_catalog", "schema_version": 1,
        "pair_count": len(rows),
        "semantic_counts": dict(Counter(r["semantic_status"] for r in rows)),
        "items": rows, "new_historical_edges": 0, "historical_graph_promoted": False,
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
    }


def refresh_writer_pair_catalog(catalog, nested):
    if (catalog.get("scope") != "observed_writer_pair_evidence_catalog"
            or catalog.get("historical_graph_promoted") is not False
            or catalog.get("new_historical_edges") != 0):
        raise ValueError("unexpected previous writer-pair catalogue")
    refreshed = deepcopy(catalog)
    open_rows = [row for row in refreshed["items"] if row["semantic_status"] == "unresolved"]
    unresolved = {unresolved_key(row): row for row in open_rows}
    if len(unresolved) != len(open_rows):
        raise ValueError("duplicate unresolved pair in previous catalogue")
    apply_stage(unresolved, NESTED_STAGE, NESTED_SCOPE, nested)
    refreshed["semantic_counts"] = dict(Counter(r["semantic_status"] for r in refreshed["items"]))
    return refreshed
