"""Read-only inverse queries over the elaborated occurrences of one index v1."""
from collections import defaultdict
from hashlib import sha256
from itertools import islice
import re

from .index import SOURCE_FINGERPRINT_SCOPE
from .instance_identity import MAX_INSTANCES
from .native_ledger import require
from .operator_lookup import encode

LIMIT = 256 * 1024


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _anchor(value):
    if value is None:
        return None
    require(isinstance(value, dict) and _text(value.get("file")), "source file")
    for field in ("line", "column"):
        n = value.get(field)
        require(n is None or (type(n) is int and n > 0), "source coordinate")
    return {k: value.get(k) for k in ("file", "line", "column")}


def _validate(index):
    require(isinstance(index, dict) and type(index.get("schema_version")) is int
            and index["schema_version"] == 1 and _text(index.get("top")), "index v1")
    entries, groups = index.get("instances"), index.get("modules")
    require(isinstance(entries, list) and 0 < len(entries) <= MAX_INSTANCES
            and isinstance(groups, list), "hierarchy")
    by_path, by_module = {}, defaultdict(list)
    for row in entries:
        require(isinstance(row, dict) and all(_text(row.get(k)) for k in ("path", "name", "module"))
                and "parent" in row, "instance")
        path, parent = row["path"], row["parent"]
        scopes = row.get("generate_scopes", [])
        require(isinstance(scopes, list) and all(_text(s) for s in scopes), "generate scopes")
        if parent is None:
            require(path == row["module"] == index["top"] and not scopes, "root")
        else:
            require(_text(parent), "parent")
        require(path == ".".join(([parent] if parent else []) + scopes + [row["name"]]),
                "instance path")
        require(path not in by_path, "duplicate instance")
        by_path[path] = row
        by_module[row["module"]].append(path)
    # Each parent is a strictly shorter path. Existence thus implies rootedness.
    require(all(i["parent"] is None or i["parent"] in by_path for i in entries), "missing parent")
    seen = set()
    for group in groups:
        require(isinstance(group, dict) and _text(group.get("name")), "module")
        name, paths = group["name"], group.get("instance_paths")
        require(name not in seen and name in by_module and isinstance(paths, list)
                and all(_text(p) for p in paths) and sorted(paths) == sorted(by_module[name]),
                "module membership")
        seen.add(name)
    require(seen == by_module.keys(), "missing module")
    return by_path, by_module


def _page(index, query, rows, summary, limit, offset, snapshot, *, total=None):
    known = len(rows) if total is None else total
    require(type(limit) is int and 1 <= limit <= 100 and type(offset) is int
            and 0 <= offset <= known, "pagination")
    digest = sha256(encode(index)).hexdigest()
    require((snapshot is None and offset == 0) or snapshot == digest, "snapshot mismatch")
    fingerprint = index.get("source_fingerprint")
    require(fingerprint is None or (isinstance(fingerprint, str)
            and re.fullmatch("[a-f0-9]{64}", fingerprint)), "source fingerprint")
    require(index.get("source_fingerprint_scope") == SOURCE_FINGERPRINT_SCOPE, "scope")
    result = dict(schema="inverse_hierarchy_v1", top=index["top"], snapshot_sha256=digest,
                  source_fingerprint=fingerprint, source_fingerprint_scope=SOURCE_FINGERPRINT_SCOPE,
                  transitive_includes_verified=False, query=query, summary=summary,
                  known=known, offset=offset, items=[], scope="indexed active hierarchy only")
    for row in islice(rows, offset, offset+limit):
        result["items"].append(row)
        if len(encode(result)) > LIMIT-256:
            result["items"].pop()
            break
    result["returned"] = len(result["items"])
    end = offset+result["returned"]
    require(end > offset or end == known, "row exceeds byte limit")
    result["next_offset"] = end if end < known else None
    require(len(encode(result)) <= LIMIT, "response limit")
    return result


def instances_of(index: dict, module: str, *, limit: int = 50, offset: int = 0,
                 snapshot: str | None = None) -> dict:
    """Return all indexed specializations by exact module name, never inferred inactive sites."""
    require(_text(module), "module name")
    paths, groups = _validate(index)
    rows, locations, definitions = [], set(), set()
    missing = roots = 0
    for path in sorted(groups.get(module, [])):
        item = paths[path]
        parent = item["parent"]
        source = _anchor(item.get("source")) if parent is not None else None
        definition = _anchor(item.get("definition_source"))
        if parent is None:
            roots += 1
        elif source and all(source.values()):
            locations.add(tuple(source.values()))
        else:
            missing += 1
        if definition and all(definition.values()):
            definitions.add(tuple(definition.values()))
        rows.append(dict(path=path, parent=parent, parent_module=paths[parent]["module"] if parent else None,
                         generate_scopes=list(item.get("generate_scopes", [])),
                         source=source, definition_source=definition))
    summary = dict(status="indexed" if rows else "not_in_index", roots=roots,
                   anchored_locations=len(locations), incomplete_locations=missing,
                   anchored_definitions=len(definitions), inactive_sites="not_inventoried")
    return _page(index, dict(kind="instances", module=module), rows, summary, limit, offset, snapshot)


def structural_impact(index: dict, module: str, *, depth: int = 8, limit: int = 50,
                      offset: int = 0, snapshot: str | None = None) -> dict:
    """Enumerate active containment only, one witness per origin and ancestor."""
    require(_text(module), "module name")
    require(type(depth) is int and 1 <= depth <= 128, "depth")
    paths, groups = _validate(index)
    origins = sorted(groups.get(module, []))

    def links():
        for origin in origins:
            child = paths[origin]
            for distance in range(1, depth+1):
                if child["parent"] is None:
                    break
                ancestor = paths[child["parent"]]
                yield origin, child, ancestor, distance
                child = ancestor

    ancestors = set()
    known = frontiers = 0
    for _, _, ancestor, distance in links():
        known += 1
        ancestors.add(ancestor["path"])
        if distance == depth and ancestor["parent"] is not None:
            frontiers += 1

    def witnesses():
        for origin, child, ancestor, distance in links():
            yield dict(origin=origin, child=child["path"], child_module=child["module"],
                       via=_anchor(child.get("source")), ancestor=ancestor["path"],
                       ancestor_module=ancestor["module"], depth=distance,
                       boundary=("root" if ancestor["parent"] is None else
                                 "depth_limit" if distance == depth else "continues"))

    summary = dict(status="indexed" if origins else "not_in_index",
                   origins=len(origins), distinct_ancestors=len(ancestors),
                   depth_frontiers=frontiers, relation="containment_only",
                   functional_effect="not_evaluated")
    query = dict(kind="impact", module=module, depth=depth)
    return _page(index, query, witnesses(), summary, limit, offset, snapshot, total=known)


def inverse_query(index: dict, module: str, view: str, *, depth: int | None = None,
                  limit: int = 50, offset: int = 0, snapshot: str | None = None) -> dict:
    """Shared dispatch for the two opt-in CLI and MCP views."""
    if view == "instances":
        require(depth is None, "depth only applies to impact")
        return instances_of(index, module, limit=limit, offset=offset, snapshot=snapshot)
    require(view == "impact", "unknown inverse view")
    return structural_impact(index, module, depth=8 if depth is None else depth,
                             limit=limit, offset=offset, snapshot=snapshot)
