"""Attach conditional guard evidence without changing writer-pair dispositions."""
from collections import Counter
from copy import deepcopy

from .writer_decode_guards import PREMISES
from .writer_pair_catalog import unresolved_key


GUARD_STATUSES = ("incompatible_under_premises", "model_witness")
GUARD_CONTRACTS = (192, 193)


def attach_guard_evidence(catalog, composed, initial):
    if (catalog.get("schema_version") != 1
            or catalog.get("scope") != "observed_writer_pair_evidence_catalog"
            or catalog.get("historical_graph_promoted") is not False
            or catalog.get("new_historical_edges") != 0):
        raise ValueError("unexpected historical writer-pair catalogue")
    result = deepcopy(catalog)
    open_rows = [r for r in result["items"] if r["semantic_status"] == "unresolved"]
    remaining = {unresolved_key(r): r for r in open_rows}
    if len(remaining) != len(open_rows):
        raise ValueError("duplicate unresolved pair in historical catalogue")
    for number, scope, report in (
        (192, "ordered_writer_composed_decode_guards", composed),
        (193, "ordered_writer_decode_initial_conditions", initial),
    ):
        premises = list(PREMISES) + (["guards_modeled_up_to_later_write_only"] if number == 193 else [])
        if (report.get("scope") != scope or report.get("premises") != premises
                or report.get("historical_graph_promoted") is not False or report.get("new_historical_edges") != 0):
            raise ValueError(f"unexpected guard evidence scope in contract {number}")
        carry = {}
        for i, receipt in enumerate(report["items"]):
            key = receipt["target"], receipt["early_ast_path"], receipt["later_ast_path"]
            row = remaining.pop(key, None)
            if row is None:
                raise ValueError(f"duplicate or out-of-scope guard evidence in contract {number}")
            if number == 192 and receipt["status"] == "outside_contract":
                carry[key] = row
                continue
            status, count = receipt["status"], receipt["guard_valuations"]
            if (status not in GUARD_STATUSES or type(count) is not int or count < 0
                    or bool(count) != (status == "model_witness")):
                raise ValueError(f"invalid model verdict in contract {number}")
            row["guard_evidence"] = {"contract": number, "item_index": i, "status": status,
                                     "guard_valuations": count, "premises": premises}
        if remaining:
            raise ValueError(f"missing prior unresolved pairs in contract {number}")
        remaining = carry
    result.update(schema_version=2, guard_counts=dict(Counter(
        r["guard_evidence"]["status"] for r in result["items"] if "guard_evidence" in r)))
    return result
