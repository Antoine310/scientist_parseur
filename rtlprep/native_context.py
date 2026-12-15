"""Paired retrieval of two-edge alternatives and qualified if predicate lines."""
from collections import defaultdict

from .native_ledger import require


def lexical(rows: dict) -> list:
    writers = defaultdict(list)
    for slot, row in rows.items():
        if len(row["lhs"]) == 1:
            writers[row["lhs"][0]].append(slot)
    edges = []
    for end, row in rows.items():
        for word in sorted(set(row["rhs"])):
            for start in writers.get(word, ()):
                require(len(edges) < 500000, "edge budget")
                edges.append((start, end))
    return edges


def paths(edges: list) -> dict:
    parents, groups = defaultdict(list), defaultdict(set)
    for a, b in edges:
        if a != b:
            parents[b].append(a)
    budget = 2000000
    for b, c in edges:
        if b == c:
            continue
        for a in parents.get(b, ()):
            budget -= 1
            require(budget >= 0, "path budget")
            if a != c:
                groups[c].add((a, b, c))
    return dict(groups)


def locations(spans: list) -> tuple:
    points = set()
    budget = 1000000
    for start, end in spans:
        require(start[0] == end[0] and 1 <= start[1] <= end[1] and start <= end, "invalid span")
        budget -= end[1]-start[1]+1
        require(budget >= 0, "line budget")
        points.update((start[0], line) for line in range(start[1], end[1]+1))
    return tuple(sorted(points))


def predicates(block: dict, scoped: list, branches: list) -> dict:
    by_slot = {r["slot"]: r for r in branches}
    guards = defaultdict(list)
    disputed = {i: actual for i, _, actual in block["disagreements"]}
    require(sorted(disputed) == sorted(r["slot"] for r in scoped), "scope partition")
    links = list(block["guards"])
    for row in scoped:
        if row["status"] == "resolved":
            i = row["slot"]
            require(row["links"] == disputed[i], "scope mismatch")
            links.extend([i, j, side] for j, side in row["links"])
    for i, j, side in links:
        branch = by_slot[j]
        require(side in ("yes", "no") and branch[side] and branch["status"] == "matched", "invalid arm")
        guards[i].append(branch["predicate"])
    return guards
