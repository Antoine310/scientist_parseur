"""Verify catalog locators against explicitly supplied offline archive bytes."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from .analysis_budgets import DEFAULT_BUDGET, measure_tree
from .census_query import _stream_sha
from .evidence_catalog import MAX_RESPONSE_BYTES, fields, load_catalog, read_metric, require

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_EXPANDED_BYTES = 512 * 1024 * 1024
MAX_MEMBERS = 10000
MAX_REPORT_BYTES = 16 * 1024 * 1024


def strict_object(pairs):
    value = {}
    for key, entry in pairs:
        require(key not in value, "ambiguous duplicate JSON member")
        value[key] = entry
    return value


def invalid_constant(token):
    raise ValueError(f"Evidence catalog: invalid JSON constant {token}")


def resolve_pointer(value, pointer):
    for encoded in pointer.split("/")[1:]:
        key = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]{0,7}", key) and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ValueError(f"Evidence catalog: unresolved pointer {pointer}")
    return value


def verify_catalog(path: Path, archives: dict[int, Path]):
    catalog, catalog_hash = load_catalog(path)
    results = verify_locators(catalog["items"], archives)
    return {
        "catalog_sha256": catalog_hash, "scope": "archive_report_and_pointer_integrity",
        "verified_items": len(results), "items": results,
    }


def verify_locators(entries, archives):
    groups = defaultdict(list)
    for entry in entries:
        groups[entry["provenance"]["artifact_id"]].append(entry)
    require(groups.keys() == archives.keys(), "supply exactly the catalog artifact IDs")
    results = {}
    for artifact, entries in groups.items():
        path = archives[artifact]
        require(path.is_file() and path.stat().st_size <= MAX_ARCHIVE_BYTES, "invalid archive size or type")
        with path.open("rb") as stream:
            digest = _stream_sha(stream)
            require(all(entry["provenance"]["archive_sha256"] == digest for entry in entries),
                    f"archive SHA-256 mismatch for {artifact}")
            with ZipFile(stream) as archive:
                members = archive.infolist()
                require(len(members) <= MAX_MEMBERS and sum(m.file_size for m in members) <= MAX_EXPANDED_BYTES,
                        "archive expansion budget")
                require(len({m.filename for m in members}) == len(members), "ambiguous archive member")
                reports = {}
                for entry in entries:
                    source = entry["provenance"]
                    member = source["report"]
                    if member not in reports:
                        try:
                            info = archive.getinfo(member)
                        except KeyError as exc:
                            raise ValueError(f"Evidence catalog: missing archive member {member}") from exc
                        require(not info.is_dir() and info.file_size <= MAX_REPORT_BYTES, "report byte budget")
                        raw = archive.read(info)
                        report_hash = sha256(raw).hexdigest()
                        try:
                            data = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object,
                                              parse_constant=invalid_constant)
                        except RecursionError as exc:
                            raise ValueError("Evidence catalog: report depth budget") from exc
                        measure_tree(data, stage="evidence_report_read",
                                     max_values=DEFAULT_BUDGET.max_graph_values,
                                     max_depth=DEFAULT_BUDGET.max_graph_depth)
                        reports[member] = (report_hash, data)
                    report_hash, data = reports[member]
                    require(report_hash == source["report_sha256"], f"report SHA-256 mismatch for {member}")
                    resolve_pointer(data, source["pointer"])
                    results[entry["id"]] = {
                        "artifact_id": artifact, "report_sha256": report_hash,
                        "pointer": source["pointer"], "status": "locator_verified",
                    }
    return results


def verify_metric_receipt(path: Path, receipt: Path, archives: dict[int, Path]):
    """Reconcile a typed response with the pinned catalog and its optional locator."""
    loaded = load_catalog(path)
    require(receipt.is_file() and receipt.stat().st_size <= MAX_RESPONSE_BYTES, "invalid metric receipt size or type")
    with receipt.open("rb") as stream:
        raw = stream.read(MAX_RESPONSE_BYTES + 1)
    require(len(raw) <= MAX_RESPONSE_BYTES, "metric receipt byte budget")
    try:
        submitted = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object, parse_constant=invalid_constant)
    except RecursionError as exc:
        raise ValueError("Evidence catalog: metric receipt depth budget") from exc
    measure_tree(submitted, stage="metric_receipt_read", max_values=DEFAULT_BUDGET.max_graph_values,
                 max_depth=DEFAULT_BUDGET.max_graph_depth)
    require(isinstance(submitted, dict) and fields(submitted.get("query"), "item_id metric kind revision scope"),
            "invalid metric receipt query")
    expected = read_metric(loaded, **submitted["query"])
    require(json.dumps(submitted, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "metric receipt differs from the catalog response")
    key = expected["query"]["item_id"]
    entries = [{"id": key, **expected["evidence"]}] if "evidence" in expected else []
    locator = verify_locators(entries, archives).get(key)
    return {
        "catalog_sha256": loaded[1], "scope": "metric_query_replay_and_locator_integrity",
        "state": expected["state"], "item_id": key, "locator": locator,
    }


def archive_args(bindings):
    sources = {}
    for value in bindings:
        key, separator, path = value.partition("=")
        require(separator and re.fullmatch(r"[1-9][0-9]{0,15}", key) and path,
                "archive binding must be ARTIFACT_ID=PATH")
        require(int(key) not in sources, "repeated artifact binding")
        sources[int(key)] = Path(path)
    return sources
