"""Resolve repeated physical branch spans by independently joining process owners."""
from collections import Counter

from .native_census import census
from .native_chains import contains
from .native_ledger import require


def resolve(owner: int | None, arms: dict, owners: dict, actual: list) -> str:
    if owner is None or any(owners.get(j) is None for j, _ in arms):
        return "unknown_process"
    selected = sorted([j, side] for j, side in arms if owners[j] == owner)
    regions = {(side, tuple(a), tuple(b)) for (_, side), (a, b) in arms.items()}
    distinct = {(side, tuple(arms[j, side][0]), tuple(arms[j, side][1])) for j, side in selected}
    if not selected or len(selected) != len(distinct) or distinct != regions:
        return "ambiguous"
    return "resolved" if selected == [list(pair) for pair in actual] else "ast_disagreement"


def build(design, root, reference, writes, branches, processes, chains):
    from pyslang import ast
    ids = {k: reference[k] for k in ("configuration_id", "population_sha256")}
    for report in (writes, branches, processes, chains):
        require(all(report[k] == v for k, v in ids.items()), "population mismatch")
    pending, owners = {}, {}
    budget = 2000000

    def observe(path, slot, family, node):
        if family == "process":
            def mark(child):
                nonlocal budget
                budget -= 1
                require(budget >= 0, "process traversal budget")
                if isinstance(child, ast.ConditionalStatement):
                    require((path, child) not in pending, "duplicate process")
                    pending[path, child] = slot

            node.body.visit(mark)
        elif family == "conditional":
            owners[path, slot] = pending.pop((path, node), None)

    require(census(design, root, observe=observe) == reference and not pending, "changed traversal")
    totals, items = Counter(), {}
    for path, block in chains["items"].items():
        if not block["disagreements"]:
            continue
        sites = reference["instances"][path]["sites"]
        rows = []
        items[path] = rows
        relations = processes["relations"][path]
        require(len(dict(relations)) == len(relations), "duplicate ownership")
        assigned = dict(relations)
        qualified = {r["slot"]: r["body"] for r in processes["items"][path]
                     if r["status"] == "matched" and sites[r["slot"]][0] == "process"}
        spans = {r["slot"]: r["span"] for r in writes["items"][path] if r["status"] == "matched"}
        choices = {r["slot"]: r for r in branches["items"][path]
                   if r["status"] == "matched" and sites[r["slot"]][0] == "conditional"}

        def checked(slot, span):
            return slot if slot in qualified and contains(qualified[slot], span) else None

        disputed = block["disagreements"]
        require(len({s for s, _, _ in disputed}) == len(disputed), "duplicate dispute")
        require(not {s for s, _, _ in disputed}.intersection(s for s, _, _ in block["guards"]),
                "already qualified")
        for slot, expected, actual in disputed:
            budget -= 2*len(choices)
            require(budget >= 0, "candidate budget")
            arms = {(j, side): r[side] for j, r in choices.items() for side in ("yes", "no")
                    if r[side] and contains(r[side], spans[slot])}
            require(sorted(arms) == sorted(map(tuple, expected)), "changed candidates")
            by_branch = {j: checked(owners[path, j], choices[j]["span"]) for j, _ in arms}
            owner = checked(assigned.get(slot), spans[slot])
            status = resolve(owner, arms, by_branch, actual)
            links = actual if status == "resolved" else []
            rows.append(dict(slot=slot, process=owner, candidates=sorted(by_branch.items()),
                             status=status, links=links))
            totals[status] += 1
            totals["links"] += len(links)
    require(sum(map(len, items.values())) == chains["totals"]["disagreements"], "changed denominator")
    return dict(schema="native_scoped_branches_v1", **ids, items=items, totals=dict(totals))
