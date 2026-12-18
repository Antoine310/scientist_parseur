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
