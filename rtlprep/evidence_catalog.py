"""Read-only, multi-design catalog of scoped RTL evidence."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re

from .census_query import _compact_bytes, _load

MAX_BYTES = 2 * 1024 * 1024
MAX_ITEMS = 2000
MAX_PAGE = 50
MAX_RESPONSE_BYTES = 128 * 1024
VERDICTS = {
    "formal_proof": {"proved"},
    "formal_cover": {"witnessed"},
    "simulation_observation": {"observed"},
    "trace_field_comparison": {"matched", "discrepant", "unqualified"},
}


def require(condition, reason):
    if not condition:
        raise ValueError(f"Evidence catalog: {reason}")


def text(value, limit=1024):
    return isinstance(value, str) and 0 < len(value) <= limit and bool(value.strip())


def hex_digest(value, size):
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{size}}}", value) is not None


def fields(value, names):
    return isinstance(value, dict) and value.keys() == set(names.split())


def validate(catalog):
    require(fields(catalog, "schema_version items") and type(catalog["schema_version"]) is int
            and catalog["schema_version"] == 1, "unsupported schema")
    require(isinstance(catalog["items"], list) and len(catalog["items"]) <= MAX_ITEMS, "item budget")
    ids = set()
    for entry in catalog["items"]:
        require(fields(entry, "id subject kind verdict claim scope assumptions limits metrics provenance"),
                "invalid item fields")
        key = entry["id"]
        require(text(key, 128) and key not in ids, "invalid or repeated ID")
        ids.add(key)
        kind = entry["kind"]
        require(text(kind, 64) and kind in VERDICTS and text(entry["verdict"], 64)
                and entry["verdict"] in VERDICTS[kind], "incompatible kind and verdict")
        subject = entry["subject"]
        require(fields(subject, "design component repository revision")
                and all(text(subject[k], 256) for k in ("design", "component", "repository"))
                and hex_digest(subject["revision"], 40), "invalid RTL subject")
        require(text(entry["claim"]) and text(entry["scope"]), "missing claim or scope")
        for field in ("assumptions", "limits"):
            values = entry[field]
            require(isinstance(values, list) and 0 < len(values) <= 16 and all(text(v) for v in values),
                    f"missing or invalid {field}")
        metrics = entry["metrics"]
        require(isinstance(metrics, dict) and len(metrics) <= 32 and all(
            text(k, 128) and type(v) is int and 0 <= v < 2**53 for k, v in metrics.items()
        ), "invalid metrics")
        source = entry["provenance"]
        require(fields(source, "repository revision run_id artifact_id archive_sha256 report report_sha256 pointer")
                and text(source["repository"], 256) and hex_digest(source["revision"], 40)
                and all(type(source[k]) is int and 0 < source[k] < 2**53 for k in ("run_id", "artifact_id"))
                and all(hex_digest(source[k], 64) for k in ("archive_sha256", "report_sha256"))
                and text(source["report"], 1024) and not re.search(r"(^|/)\.\.?(/|$)|^/|\\", source["report"])
                and text(source["pointer"], 1024) and re.fullmatch(r"(?:/(?:[^/~]|~[01])*)+", source["pointer"]),
                "invalid report provenance")
        require(len(_compact_bytes(entry)) <= MAX_RESPONSE_BYTES // 2, "item byte budget")


def load_catalog(path: Path):
    catalog, digest = _load(path, MAX_BYTES)
    validate(catalog)
    return catalog, digest


def query_catalog(loaded, *, design=None, kind=None, item_id=None, limit=20, offset=0):
    catalog, digest = loaded
    require(type(limit) is int and 1 <= limit <= MAX_PAGE, "invalid limit")
    require(type(offset) is int and offset >= 0, "invalid offset")
    require(kind is None or (text(kind, 64) and kind in VERDICTS), "unknown kind")
    require(design is None or text(design, 256), "invalid design")
    require(item_id is None or text(item_id, 128), "invalid item ID")
    matches = [
        item for item in catalog["items"]
        if (design is None or item["subject"]["design"] == design)
        and (kind is None or item["kind"] == kind)
        and (item_id is None or item["id"] == item_id)
    ]
    page = {
        "schema_version": 1, "catalog_sha256": digest, "total": len(matches), "offset": offset,
        "next_offset": None, "items": [],
    }
    for item in matches[offset:offset + limit]:
        page["items"].append(item)
        if len(_compact_bytes(page)) > MAX_RESPONSE_BYTES - 32:
            page["items"].pop()
            break
    end = offset + len(page["items"])
    if end < len(matches):
        page["next_offset"] = end
    return deepcopy(page)
