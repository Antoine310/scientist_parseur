"""Reconcile PR146 target refusals with prior native positional evidence."""

from copy import deepcopy

from .consolidated_alu_candidates import digest


IDENTITY = ("ast_path", "instance", "context", "source")
MEMBER = "member_access_outside_legacy_target_gate"
GENERATED = "generate_scoped_target_outside_legacy_flat_gate"
MAX_SITES = 20000


def keyed(rows):
    if len(rows) > MAX_SITES:
        raise ValueError("target_reconciliation_budget")
    by_path = {r["ast_path"]: r for r in rows}
    if len(by_path) != len(rows):
        raise ValueError("duplicate_target_occurrence")
    return by_path


def same_occurrence(a, b):
    if any(a[k] != b[k] for k in IDENTITY):
        raise ValueError("target_occurrence_identity_disagreement")
    if a["historical_flat_assignment_id"] is not None or b["historical_flat_assignment_id"] is not None:
        raise ValueError("unexpected_historical_flat_identity")


def reconcile_refused_targets(omissions, target_audit, generated_audit):
    """Inputs must have verified common AST, index and graph byte digests."""
    for report in (omissions, target_audit, generated_audit):
        if report["schema_version"] != 1 or report["historical_graph_promoted"] is not False:
            raise ValueError("unproven_report_provenance")
    if not all(report["historical_replay_exact"] is True for report in (target_audit, generated_audit)):
        raise ValueError("unproven_historical_replay")
    if (omissions["new_historical_edges"] != 0 or generated_audit["new_historical_edges"] != 0
            or target_audit["counts"]["new_records"] != 0 or target_audit["counts"]["new_edges"] != 0):
        raise ValueError("unexpected_native_promotion")

    refusals = keyed([r for r in omissions["items"] if r["classification"] == "unsupported_target"])
    targets = keyed(target_audit["items"])
    generated = keyed(generated_audit["items"])
    others = keyed(generated_audit["other_targets"])
    if set(refusals) != set(targets) or set(generated) | set(others) != set(targets) or set(generated) & set(others):
        raise ValueError("target_population_disagreement")
    rows = []
    counts = {"member_sites": 0, "member_positions": 0, "generated_sites": 0, "generated_positions": 0}
    for path, receipt in refusals.items():
        old = targets[path]
        same_occurrence(receipt, old)
        if receipt["status"] != "target_still_refused" or not old["exact_target"]:
            raise ValueError("unproven_refused_target")
        if path in others:
            if old != others[path] or old["reason"] != MEMBER or receipt["family"] != "member_target":
                raise ValueError("member_target_provenance_disagreement")
            native = old
            records = old["existing_typed_positions"]
            if not old["field"] or not records or old["member_channel_status"] != "existing_position_evidence":
                raise ValueError("missing_native_member_positions")
            if not {r["record_id"] for r in records} <= set(old["existing_member_record_ids"]):
                raise ValueError("unproven_member_record_identity")
            producer, kind = 107, "existing_member_positions"
            counts["member_sites"] += 1
            counts["member_positions"] += len(records)
        else:
            native = generated[path]
            same_occurrence(old, native)
            if (old["reason"] != GENERATED or receipt["family"] != "named_target"
                    or old["existing_typed_positions"] or old["exact_target"] != native["exact_target"]
                    or old["occurrence_ordinal"] != native["occurrence_ordinal"]
                    or native["coverage"] != "scoped_fixed_nba_candidates" or not native["records"]):
                raise ValueError("unproven_generated_position_evidence")
            records = native["records"]
            producer, kind = 108, "generate_nba_sampled_positions"
            counts["generated_sites"] += 1
            counts["generated_positions"] += len(records)
        rows.append({
            "receipt": deepcopy(receipt), "exact_target": old["exact_target"],
            "native_evidence": {"producer_pr": producer, "kind": kind, "row_sha256": digest(native),
                                "occurrence_ordinal": old["occurrence_ordinal"],
                                "positions": deepcopy(records)},
        })
    return {"schema_version": 1, "scope": "pr146_refused_targets_with_prior_positional_evidence",
            "items": rows, "counts": dict(counts, sites=len(rows)), "new_records": 0,
            "historical_graph_promoted": False, "new_historical_edges": 0}
