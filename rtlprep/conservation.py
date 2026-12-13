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
