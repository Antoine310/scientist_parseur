"""Bounded read-only view over an explicitly selected writer-pair catalogue."""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from .census_query import INPUTS, MAX_REPORT_BYTES, _compact_bytes, _load
from .knowledge_query import MAX_PAGE, MAX_RESPONSE_BYTES, nat, pointer, sha, string
from .writer_pair_catalog import NESTED_STAGE, ORDERED, STAGES
from .writer_pair_relations import MAX_PAIRS
from .writer_pair_guard_evidence import GUARD_CONTRACTS, GUARD_STATUSES, PREMISES


STATUSES = ("not_evaluated_for_this_syntax", "qualified_local", "excluded_exact_elaboration", "unresolved")
RELATIONS = {ORDERED: True, "different_branches_of_same_construct": True,
             "different_process": False, "syntax_order_unresolved": False}


def require(ok, reason):
    if not ok:
        raise ValueError("writer-pair catalog: " + reason)


def validate_receipts(row, ordered, stages):
    link = row["syntax_receipt"]
    require(isinstance(link, dict) and set(link) == {"contract", "target_index", "pair_index"}
            and type(link["contract"]) is int and link["contract"] == 181 and nat(link["target_index"]) and nat(link["pair_index"]),
            "invalid syntax receipt")
    status = row["semantic_status"]
    receipts = row["semantic_receipts"]
    require(isinstance(receipts, list), "invalid semantic receipts")
    if not ordered:
        require(status == STATUSES[0] and not receipts, "non-ordered pair has semantic receipts")
        return
    require(1 <= len(receipts) <= len(stages) and status in STATUSES[1:], "invalid ordered pair status")
    for number, item in zip(stages, receipts):
        require(isinstance(item, dict) and type(item.get("contract")) is int and item["contract"] == number and nat(item.get("item_index")),
                "invalid semantic receipt")
        if item.get("status") == "unresolved":
            require(set(item) == {"contract", "item_index", "status", "reason"} and string(item["reason"], 1024),
                    "invalid unresolved receipt")
        else:
            require(item is receipts[-1] and set(item) == {"contract", "item_index", "status"}
                    and item.get("status") == (STATUSES[2] if number == 184 else STATUSES[1]),
                    "invalid terminal receipt")
    require(receipts[-1]["status"] == status and (status != "unresolved" or len(receipts) == len(stages)),
            "semantic status disagreement")


def validate_model_receipt(evidence):
    require(isinstance(evidence, dict) and set(evidence) == {
        "contract", "item_index", "status", "guard_valuations", "premises"},
        "invalid guard evidence")
    number, status, count = (evidence[k] for k in ("contract", "status", "guard_valuations"))
    require(type(number) is int and number in GUARD_CONTRACTS and nat(evidence["item_index"])
            and status in GUARD_STATUSES and nat(count) and bool(count) == (status == "model_witness"),
            "invalid guard model verdict")
    expected = list(PREMISES) + (["guards_modeled_up_to_later_write_only"] if number == 193 else [])
    require(evidence["premises"] == expected, "invalid guard model premises")


def load_pair_catalog(path):
    path = Path(path)
    report, digest = _load(path, MAX_REPORT_BYTES)
    summary, _ = _load(path.with_name("summary.json"), MAX_REPORT_BYTES)
    require(summary.get("status") == "passed" and isinstance(summary.get("cases"), dict),
            "missing adjacent passing summary")
    entries = [r for r in summary["cases"].values() if isinstance(r, dict) and r.get("detail_file") == path.name]
    require(len(entries) == 1 and entries[0].get("detail_sha256") == digest, "catalogue bytes differ from summary")
    entry = entries[0]
    hashes, lineage = entry.get("input_sha256"), entry.get("semantic_detail_sha256")
    require(isinstance(hashes, dict) and set(hashes) == set(INPUTS) and all(sha(v) for v in hashes.values()),
            "invalid input hashes")
    require(isinstance(lineage, dict), "invalid report provenance")
    stages = (*STAGES, NESTED_STAGE) if str(NESTED_STAGE) in lineage else tuple(STAGES)
    references = {"178": entry.get("pr178_detail_sha256"), "181": entry.get("pr181_detail_sha256")}
    if NESTED_STAGE in stages:
        references["187"] = entry.get("pr187_detail_sha256")
    require(set(lineage) == set(map(str, stages)) and all(sha(v) for v in (*lineage.values(), *references.values())),
            "invalid report provenance")
    version = report.get("schema_version")
    require(type(version) is int and version in (1, 2)
            and report.get("scope") == "observed_writer_pair_evidence_catalog"
            and report.get("historical_graph_promoted") is False
            and type(report.get("new_historical_edges")) is int and report["new_historical_edges"] == 0
            and all(report.get(k) == "not_proven" for k in ("cpu_reachability", "priority", "timing")),
            "unsupported scope or claims")
    if version == 2:
        guard_lineage = entry.get("guard_detail_sha256")
        require(isinstance(guard_lineage, dict) and set(guard_lineage) == {"190", "191", "192", "193"}
                and all(sha(v) for v in guard_lineage.values()), "invalid guard report provenance")
        references.update(guard_lineage)
    rows = report.get("items")
    require(isinstance(rows, list) and len(rows) <= MAX_PAIRS, "invalid pair population")
    seen, counts = set(), Counter()
    seen_citations, guard_citations = set(), set()
    guard_counts = Counter()
    for row in rows:
        require(isinstance(row, dict), "invalid pair record")
        keys = {"target", "first_ast_path", "second_ast_path", "relation", "evidence_ast_path",
                "semantic_status", "syntax_receipt", "semantic_receipts"}
        if version == 2 and row.get("semantic_status") == "unresolved":
            keys.add("guard_evidence")
        require(set(row) == keys, "invalid pair record")
        if "guard_evidence" in row:
            evidence = row["guard_evidence"]
            validate_model_receipt(evidence)
            citation = evidence["contract"], evidence["item_index"]
            require(citation not in guard_citations, "duplicate guard evidence receipt")
            guard_citations.add(citation)
            guard_counts[evidence["status"]] += 1
        target, first, second = (row[k] for k in ("target", "first_ast_path", "second_ast_path"))
        require(string(target, 1024) and pointer(first) and pointer(second) and first < second,
                "invalid pair target or pointer")
        require((target, first, second) not in seen, "duplicate pair")
        seen.add((target, first, second))
        relation, evidence = row["relation"], row["evidence_ast_path"]
        require(isinstance(relation, str) and relation in RELATIONS
                and (pointer(evidence) if RELATIONS[relation] else evidence is None), "invalid relation evidence")
        require(relation != ORDERED or evidence in (first, second), "invalid ordered first site")
        validate_receipts(row, relation == ORDERED, stages)
        citation = row["syntax_receipt"]
        position = citation["target_index"], citation["pair_index"]
        require(position not in seen_citations, "duplicate syntax receipt")
        seen_citations.add(position)
        counts[row["semantic_status"]] += 1
    require(type(report.get("pair_count")) is int and type(entry.get("pair_count")) is int
            and report["pair_count"] == entry["pair_count"] == len(rows)
            and report.get("semantic_counts") == entry.get("semantic_counts") == counts,
            "catalogue count disagreement")
    if version == 2:
        require(report.get("guard_counts") == entry.get("guard_counts") == guard_counts,
                "catalogue guard count disagreement")
    return {**report, "catalog_sha256": digest, "input_sha256": hashes,
            "referenced_detail_sha256": {**references, **lineage}}


def query_pair_catalog(catalog, *, target=None, ast_path=None, status=None, limit=20, offset=0, guard_status=None):
    require(target is None or string(target, 1024), "invalid target")
    require(ast_path is None or pointer(ast_path), "invalid AST pointer")
    require(status is None or status in STATUSES, "invalid status")
    require(guard_status is None or guard_status in GUARD_STATUSES, "invalid guard status")
    require(guard_status is None or catalog["schema_version"] == 2, "guard evidence not available in this edition")
    require(type(limit) is int and 1 <= limit <= MAX_PAGE and nat(offset), "invalid page")
    matched = [r for r in catalog["items"] if (target is None or target == r["target"])
               and (ast_path is None or ast_path in (r["first_ast_path"], r["second_ast_path"]))
               and (status is None or status == r["semantic_status"])
               and (guard_status is None or guard_status == r.get("guard_evidence", {}).get("status"))]
    page = deepcopy(matched[offset:offset + limit])
    answer = {k: deepcopy(catalog[k]) for k in ("schema_version", "scope", "catalog_sha256",
              "input_sha256", "referenced_detail_sha256", "cpu_reachability", "priority", "timing",
              "historical_graph_promoted")}
    answer.update(items=page, total=len(matched), limit=limit, offset=offset,
                  next_offset=offset + len(page) if offset + len(page) < len(matched) else None,
                  source_freshness="not_checked")
    require(len(_compact_bytes(answer)) <= MAX_RESPONSE_BYTES, "page byte budget; reduce limit")
    return answer
