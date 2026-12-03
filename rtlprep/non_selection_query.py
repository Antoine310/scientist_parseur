"""Bounded read-only view over an operator-selected local contract catalog."""
from collections import Counter
from copy import deepcopy
import re

from .census_query import INPUTS, MAX_REPORT_BYTES, MAX_ROWS, _compact_bytes, _load
from .knowledge_query import MAX_PAGE, MAX_RESPONSE_BYTES, nat, pointer, sha, source_location, string


def require(ok, reason):
    if not ok:
        raise ValueError("non-selection catalog: " + reason)


def contract_key(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,8}", value) is not None


def load_catalog(path):
    report, _ = _load(path, MAX_REPORT_BYTES)
    require(report.get("schema_version") == 1 and type(report.get("schema_version")) is int
            and report.get("scope") == "non_selection_local_contract_catalog"
            and report.get("historical_graph_promoted") is False
            and type(report.get("new_historical_edges")) is int and report["new_historical_edges"] == 0
            and report.get("functional_influence") == "not_proven"
            and report.get("design_coverage") == "not_measured", "unsupported scope or claims")
    hashes = report.get("input_sha256")
    require(isinstance(hashes, dict) and set(hashes) == set(INPUTS)
            and all(sha(x) for x in hashes.values()), "invalid input hashes")
    lineage = report.get("sibling_detail_sha256")
    require(isinstance(lineage, dict) and "156" in lineage
            and all(contract_key(k) and sha(v) for k, v in lineage.items()), "invalid report provenance")
    rows = report.get("items")
    require(isinstance(rows, list) and len(rows) <= MAX_ROWS, "invalid occurrence population")
    previous = ""
    admissions, opened, with_refusal, total_refusals = Counter(), 0, 0, 0
    contracts = set(lineage) - {"156"}
    for row in rows:
        require(isinstance(row, dict) and pointer(row.get("ast_path")) and row["ast_path"] > previous
                and string(row.get("instance"), 1024) and sha(row.get("census_row_sha256"))
                and source_location(row.get("source")) and "admission" in row,
                "invalid or unordered occurrence")
        previous = row["ast_path"]
        admitted, refusals = row["admission"], row.get("refusals")
        require(admitted is None or (contract_key(admitted) and admitted in contracts), "unknown admission contract")
        require(isinstance(refusals, list) and len(refusals) <= len(contracts), "invalid refusal list")
        prior = ""
        for refusal in refusals:
            require(isinstance(refusal, dict) and set(refusal) == {"contract", "reason"}
                    and contract_key(refusal["contract"]) and refusal["contract"] in contracts
                    and prior < refusal["contract"] and refusal["contract"] != admitted
                    and string(refusal["reason"], 1024), "invalid refusal evidence")
            prior = refusal["contract"]
        total_refusals += len(refusals)
        if admitted is None:
            opened += 1
            with_refusal += bool(refusals)
        else:
            admissions[admitted] += 1
    counts = report.get("counts")
    require(isinstance(counts, dict), "missing catalog counts")
    computed = {"population": len(rows), "admitted": len(rows) - opened, "remaining": opened,
                "admitted_by_contract": {k: admissions[k] for k in contracts},
                "remaining_with_refusal": with_refusal, "remaining_without_refusal": opened - with_refusal,
                "refusal_events": total_refusals}
    require(all(counts.get(k) == v for k, v in computed.items()), "catalog count disagreement")
    return report


def query_catalog(catalog, *, ast_path=None, instance=None, status=None,
                  admitted_by=None, refused_by=None, limit=20, offset=0):
    require(ast_path is None or pointer(ast_path), "invalid AST pointer")
    require(instance is None or string(instance, 1024), "invalid instance")
    require(status is None or status in ("admitted", "open"), "invalid status")
    require(admitted_by is None or contract_key(admitted_by), "invalid admitting contract")
    require(refused_by is None or contract_key(refused_by), "invalid refusing contract")
    require(type(limit) is int and 1 <= limit <= MAX_PAGE and nat(offset), "invalid page")
    matched = [r for r in catalog["items"] if (ast_path is None or r["ast_path"] == ast_path)
               and (instance is None or r["instance"] == instance)
               and (status is None or (r["admission"] is None) == (status == "open"))
               and (admitted_by is None or r["admission"] == admitted_by)
               and (refused_by is None or any(x["contract"] == refused_by for x in r["refusals"]))]
    page = deepcopy(matched[offset:offset + limit])
    result = {
        "schema_version": 1, "scope": catalog["scope"], "input_sha256": dict(catalog["input_sha256"]),
        "sibling_detail_sha256": dict(catalog["sibling_detail_sha256"]), "items": page,
        "total": len(matched), "limit": limit, "offset": offset,
        "next_offset": offset + len(page) if offset + len(page) < len(matched) else None,
        "source_freshness": "not_checked", "design_coverage": "not_measured",
        "functional_influence": "not_proven", "historical_graph_promoted": False,
    }
    require(len(_compact_bytes(result)) <= MAX_RESPONSE_BYTES, "page byte budget; reduce limit")
    return result
