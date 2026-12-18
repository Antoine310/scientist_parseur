"""Checked direct Boolean guards on single-process edge NBA decisions."""
from rtlprep.native_ledger import require


def extract(data, instance, target):
    facts = data["facts"][instance]
    writes = {k: v for k, v in facts.items() if v["lhs"] == [target]}
    require(bool(writes), "missing writer")
    timing = next(iter(writes.values()))["timing"]
    require(timing["status"] == "edge_nba_if_reached" and len(timing["events"]) == 1
            and timing["events"][0][0] == "posedge", "unsupported event")
    decisions = data["decisions"][instance]
    decision = decisions[next(iter(writes))]
    require(decision["status"] == "local_paths" and decision["target"] == target
            and writes.keys() == decision["writes"].keys(), "writer population")
    for key, fact in writes.items():
        require(fact["instance"] == instance and str(fact["slot"]) == key
                and fact["timing"] == timing and fact["operator"] == "<="
                and fact["status"] == "physical" and decisions[key] == decision
                and decision["writes"][key] == {k: fact[k] for k in ("span", "rhs")},
                "conflicting provenance")
    tests = decision["tests"]
    require(0 < len(tests) <= 8 and all(len(t["predicate"]) == 1 and
            t["predicate"][0].isidentifier() for t in tests.values()), "guard domain")
    return dict(instance=instance, timing=timing, decision=decision)


def truth_table(record):
    """Expand path cubes only for a complete disjoint Boolean partition."""
    from itertools import product

    decision = record["decision"]
    predicates = {int(k): t["predicate"][0] for k, t in decision["tests"].items()}
    names = sorted(set(predicates.values()))
    require(1 <= len(names) <= 8, "guard count")
    result = {}
    reached = set()
    for values in product((0, 1), repeat=len(names)):
        controls = dict(zip(names, values))
        active = []
        for i, path in enumerate(decision["paths"]):
            require(all(side in ("yes", "no") and key in predicates
                        for key, side in path["arms"]), "unknown branch")
            if all(controls[predicates[key]] == (side == "yes") for key, side in path["arms"]):
                active.append((i, path))
        require(len(active) == 1, "overlap or gap")
        i, path = active[0]
        reached.add(i)
        ordered = path["ordered"]
        require(path["last"] == (ordered[-1] if ordered else None)
                and all(str(k) in decision["writes"] for k in ordered), "priority drift")
        result["".join(map(str, values))] = dict(path=i, ordered=ordered,
                                                winner=path["last"], masked=ordered[:-1])
    require(len(reached) == len(decision["paths"]), "unreachable cube")
    return dict(names=names, rows=result)
