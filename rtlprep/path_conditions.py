"""Local constraints on structural paths. Never assume a shared activation."""
from itertools import combinations

from .native_ledger import require

SCOPE = ("Guards cover qualified if arms only. Opposite arms exclude one common evaluation, "
         "not different evaluations or cycles. NBA updates are deferred if reached. "
         "Decision indices refer to local paths, not feasible schedules. "
         "No common clock, end-to-end feasibility, latency or influence inferred.")


def opposite(left, right):
    """Report a shared branch identity, never match text across scopes."""
    owner = left["timing"].get("owner")
    if (owner is None or left["instance"] != right["instance"]
            or owner != right["timing"].get("owner")
            or any(w["guard_status"] != "if_view_only" for w in (left, right))):
        return []
    arms = {g["slot"]: g for g in left["guards"]}
    conflicts = []
    for g in right["guards"]:
        other = arms.get(g["slot"])
        if other is None:
            continue
        require(g["span"] == other["span"], "guard coordinate drift")
        if g["arm"] != other["arm"]:
            require({g["arm"], other["arm"]} == {"yes", "no"}, "invalid guard polarity")
            conflicts.append(g["slot"])
    return sorted(conflicts)


def local_decision(rule, slot):
    if rule["status"] == "refused":
        return dict(status="refused", reason=rule["reason"])
    require(rule["status"] == "local_paths" and str(slot) in rule["writes"], "decision identity")
    reached, last = [], []
    for j, route in enumerate(rule["paths"]):
        seq = route["ordered"]
        require(route["last"] == (seq[-1] if seq else None), "last write drift")
        if slot in seq:
            reached.append(j)
            if route["last"] == slot:
                last.append(j)
    require(reached, "unreferenced site")
    return dict(status="local_paths", reached=reached, last=last)


def annotate(graph, nodes, sites):
    data = graph.view.data

    def lookup(site):
        return data["facts"][site[0]][str(site[1])]

    steps, boundaries, conflicts = [], [], []
    for j, site in enumerate(sites):
        if site is None:
            steps.append(dict(kind="shared_symbol"))
            continue
        w = lookup(site)
        timing = w["timing"]["status"]
        step = dict(kind="assignment", timing=timing, guard_status=w["guard_status"],
                    arms=[[g["slot"], g["arm"]] for g in w["guards"]], alternatives=[])
        if timing == "edge_nba_if_reached":
            boundaries.append(j)
            rule = data["decisions"][site[0]][str(site[1])]
            step["decision"] = local_decision(rule, site[1])
        for dest, other in graph.forward[nodes[j]]:
            if dest != nodes[j+1] or other is None or other == site:
                continue
            alt = lookup(other)
            ids = opposite(w, alt)
            if ids:
                step["alternatives"].append(dict(site=list(other), span=alt["span"], opposite_if=ids))
        steps.append(step)
    for i, j in combinations(assignment_indices(sites), 2):
        ids = opposite(lookup(sites[i]), lookup(sites[j]))
        if ids:
            conflicts.append(dict(steps=[i, j], opposite_if=ids))
    return dict(steps=steps, conditional_nba_steps=boundaries, opposite_on_path=conflicts,
                feasible="unknown")


def assignment_indices(sites):
    return [i for i, site in enumerate(sites) if site is not None]
