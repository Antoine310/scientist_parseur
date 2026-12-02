"""Build a versioned catalog of evidence on the same PR146 reference."""

from copy import deepcopy

from .census_query import INPUTS
from .knowledge_query import digest, pointer, require, sha


LOCAL_PRODUCERS = tuple(range(147, 153))
PRODUCERS = (146, *LOCAL_PRODUCERS, 153)
SCHEMA = "rtlprep_omission_knowledge"
MAX_ROWS = 20000


def build_catalog(reports, input_sha256):
    """Caller verifies each archived manifest and its detail file digests."""
    require(set(reports) == set(PRODUCERS), "missing or unexpected omission producer")
    require(set(input_sha256) == set(INPUTS) and all(sha(v) for v in input_sha256.values()),
            "invalid common input digests")
    rows = {}
    source = reports[146]
    for pr, report in reports.items():
        require(report["schema_version"] == 1 and report["historical_graph_promoted"] is False
                and report["new_historical_edges"] == 0 and len(report["items"]) <= MAX_ROWS,
                f"invalid omission report {pr}")
    for receipt in source["items"]:
        path = receipt["ast_path"]
        require(pointer(path) and path not in rows and receipt["historical_flat_assignment_id"] is None,
                "invalid or duplicate omission identity")
        kind = receipt["classification"]
        require(kind in ("selection_gate_missed_syntax", "unsupported_target"), "unknown omission class")
        rows[path] = {"receipt": receipt, "evidence": None, "producer_refusals": []}

    def populate(receipt, pr, native, status):
        path = receipt["ast_path"]
        require(path in rows and rows[path]["receipt"] == receipt, "omission receipt disagreement")
        row = rows[path]
        require(row["evidence"] is None, "duplicate omission evidence")
        row["evidence"] = {"status": status, "producer_pr": pr, "native_row_sha256": digest(native)}

    for pr in LOCAL_PRODUCERS:
        observed = set()
        for native in reports[pr]["items"]:
            path = native["ast_path"]
            require(path not in observed, "duplicate native occurrence")
            observed.add(path)
            receipt = {key: value for key, value in native.items() if key not in ("candidate", "reason")}
            require(path in rows and rows[path]["receipt"] == receipt
                    and receipt["classification"] == "selection_gate_missed_syntax",
                    "unproven local occurrence")
            require(("candidate" in native) != ("reason" in native), "ambiguous native verdict")
            if "candidate" in native:
                populate(receipt, pr, native, "binary_local_candidate")
            else:
                rows[path]["producer_refusals"].append(
                    {"producer_pr": pr, "reason": native["reason"], "native_row_sha256": digest(native)})
    for native in reports[153]["items"]:
        receipt = native["receipt"]
        require(receipt["classification"] == "unsupported_target", "invalid refused-target evidence")
        populate(receipt, 153, native, "prior_positional_evidence")
    require(all(row["evidence"] is not None for row in rows.values()), "unresolved catalog population")
    require(reports[153]["new_records"] == 0, "unexpected new target records")
    return deepcopy({
        "schema": SCHEMA, "schema_version": 1, "input_sha256": input_sha256,
        "source_reports": {str(pr): {"sha256": digest(reports[pr]), "report": reports[pr]} for pr in PRODUCERS},
        "items": list(rows.values()),
        "design_coverage": "not_measured", "functional_influence": "not_proven",
        "historical_graph_promoted": False,
    })
