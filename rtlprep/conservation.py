"""Orthogonal RQ1 counts on an immutable occurrence denominator."""
from collections import Counter

from .completeness import STATUSES

AXES = {"representation": STATUSES,
        "fields": ("match", "mismatch", "unassessed"),
        "source_line": ("verified", "unavailable", "unassessed"),
        "mcp_line": ("verified", "unavailable", "unassessed")}


def summarize(rows):
    seen, groups = set(), {}
    for row in rows:
        key = row["id"]
        if key in seen:
            raise ValueError("duplicate reference")
        seen.add(key)
        group = groups.setdefault(row["family"], {axis: Counter(dict.fromkeys(states, 0))
                                                   for axis, states in AXES.items()})
        for axis, states in AXES.items():
            value = row[axis] if axis == "representation" else row.get(axis, "unassessed")
            if value not in states:
                raise ValueError("invalid conservation state")
            group[axis][value] += 1
    return groups


def reference(ast, report, root):
    """Repeat the independent v1 census, checking the complete opened-file set."""
    from pathlib import Path
    from .census_query import file_sha
    from .completeness_delta import snapshot
    from .completeness_reference import digest, inventory

    rows = snapshot(report)
    cfg = report["configuration"]
    root = root.resolve()
    opened = cfg["opened_files_sha256"]
    if not opened or not set(cfg["declared_sources"]) <= opened.keys():
        raise ValueError("unbound source set")
    for filename, sha in opened.items():
        path = (root / filename).resolve()
        if not path.is_relative_to(root) or file_sha(path) != sha:
            raise ValueError("source mismatch")

    def normalize(name):
        return Path(name).resolve().relative_to(root).as_posix()

    sites, _, unmapped, opaque = inventory(ast, cfg["top"], report["configuration_id"], normalize)
    if (opaque or digest(sites) != report["reference_population_sha256"]
            or unmapped != report["unmapped_ast_kinds"] or len(rows) != len(sites)):
        raise ValueError("reference mismatch")
    return dict(configuration_id=report["configuration_id"], ast_sha256=report["ast_sha256"],
                population=digest(sites), unmapped=unmapped, opened=opened, items=sites)
