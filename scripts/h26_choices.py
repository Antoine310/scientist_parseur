"""Reconcile an opt-in compiler against all frozen keys, then qualify the new equations."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.extended_priority import Extended
from rtlprep.guarded_priority import Guarded
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from rtlprep.process_coverage import measure
from scripts.h26_choice_reference import cohort, seal
from scripts.h26_obstacles import baseline, inventory
from scripts.h26_proof import prove_all
from scripts.h26_reference import history, TERNARY


PIN = "bd40b345c508991b7065ae1d55e39fc2bd2f2436143703407df446ea4639d3c6"


def difference(before, after, scope):
    old, new = keyed(before["items"]), keyed(after["items"])
    require(new.keys() == old.keys() and scope <= old.keys(), "changed denominator")
    changes = []
    for key in sorted(old):
        prev, cur = old[key], new[key]
        if key not in scope:
            require(encode(cur) == encode(prev), "changed frozen row")
            continue
        require(prev["status"] == "refused" and cur["status"] in ("refused", "compiled")
                and encode(cur["inventory"]) == encode(prev["inventory"])
                and cur["writes"] == prev["writes"], "changed selected process")
        changes.append(dict(cur, initial_reason=prev["reason"]))
    return changes


def experiment(args, groups, prior, compilers):
    original = baseline(args, groups, prior)
    selection = {(r["instance"], r["slot"]): compilers[r["reason"]] for r in original["items"]
                 if r["instance"] not in groups[0] and r.get("reason") in compilers}

    def choose(o, s, *rest):
        return selection.get((o, s), Extended)(o, s, *rest)

    after = measure(*args, compiler=choose) if selection else original
    changes = difference(original, after, set(selection))
    return dict(configuration_id=after["configuration_id"], population_sha256=after["population_sha256"],
                prior=prior["compiler_sha256"], changes=changes, results_sha256=digest(after["items"]),
                scopes=[dict(Counter(r["status"] for r in after["items"] if r["instance"] in owners))
                        for owners in groups])


def run(reports, root, stem, folder):
    prior = history(folder, stem)
    args, groups = inventory(reports, root, stem)
    result = experiment(args, groups, prior, {TERNARY: Guarded})
    proofs = {}
    if stem == "cva6-rv64":
        cases = cohort(reports, root, folder)
        require(seal(cases) == PIN, "reference drift")
        selected = keyed(result["changes"])
        require(selected.keys() == cases.keys() and all(v["status"] == "compiled" for v in selected.values()),
                "incomplete conditional cohort")
        proofs = prove_all(cases, {k: v["rule"] for k, v in selected.items()})
        require(len(proofs) == 16 and sum(len(r["keys"]) for r in proofs.values()) == 71, "proof partition")
    return dict(result, schema="h26_choices_v1", proofs=proofs)


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["scopes"], len(result["proofs"]))
