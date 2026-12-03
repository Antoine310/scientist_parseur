"""Build a versioned catalog of evidence on the same PR146 reference."""

from copy import deepcopy

from .census_query import INPUTS, MAX_REPORT_BYTES, _load
from .knowledge_query import MAX_PAGE, MAX_RESPONSE_BYTES, _compact_bytes, digest, nat, pointer, require, sha, string


LOCAL_PRODUCERS = tuple(range(147, 153))
PRODUCERS = (146, *LOCAL_PRODUCERS, 153)
SCHEMA = "rtlprep_omission_knowledge"
MAX_ROWS = 20000
EVIDENCE_STATUSES = ("binary_local_candidate", "prior_positional_evidence")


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


def load_catalog(path):
    catalog, _ = _load(path, MAX_REPORT_BYTES)
    require(catalog.get("schema") == SCHEMA and catalog.get("schema_version") == 1,
            "unsupported omission catalog")
    try:
        native = catalog["source_reports"]
        require(set(native) == {str(pr) for pr in PRODUCERS}, "invalid omission producer register")
        rebuilt = build_catalog({pr: native[str(pr)]["report"] for pr in PRODUCERS}, catalog["input_sha256"])
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid omission catalog payload") from exc
    require(catalog == rebuilt, "omission catalog provenance disagreement")
    return catalog


def query_catalog(catalog, *, ast_path=None, instance=None, status=None,
                  include_native=False, limit=20, offset=0):
    require(ast_path is None or pointer(ast_path), "invalid omission AST pointer")
    require(instance is None or string(instance, 1024), "invalid omission instance")
    require(status is None or status in EVIDENCE_STATUSES, "invalid omission evidence status")
    require(type(include_native) is bool and type(limit) is int and 1 <= limit <= MAX_PAGE
            and nat(offset), "invalid omission page")
    matched = [row for row in catalog["items"] if
               (ast_path is None or row["receipt"]["ast_path"] == ast_path)
               and (instance is None or row["receipt"]["instance"] == instance)
               and (status is None or row["evidence"]["status"] == status)]
    page = deepcopy(matched[offset:offset + limit])
    if include_native:
        for row in page:
            path = row["receipt"]["ast_path"]
            producer = row["evidence"]["producer_pr"]
            native = catalog["source_reports"][str(producer)]["report"]["items"]
            row["native_evidence"] = deepcopy(next(item for item in native
                if item.get("ast_path", item.get("receipt", {}).get("ast_path")) == path))
    result = {
        "schema_version": 1, "input_sha256": dict(catalog["input_sha256"]), "items": page,
        "total": len(matched), "limit": limit, "offset": offset,
        "next_offset": offset + len(page) if offset + len(page) < len(matched) else None,
        "source_freshness": "not_checked", "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }
    require(len(_compact_bytes(result)) <= MAX_RESPONSE_BYTES, "omission page byte budget; reduce limit")
    return result
