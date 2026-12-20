"""Reconcile all index attempts, validate each local register link, then share identical checks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.completeness_reference import digest
from rtlprep.guarded_priority import Guarded
from rtlprep.indexed_priority import Indexed
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from rtlprep.register_links import register_links
from scripts.h26_choices import experiment
from scripts.h26_memory_proof import projection, miter, prove
from scripts.h26_memory_reference import cohort, verify_link, simulate
from scripts.h26_obstacles import inventory
from scripts.h26_reference import history, INDEX, TERNARY


PINS = {"cv32e40p": "f33cf606c0ae218df61206dcfe7cb066dc813d4ed2e85332b36ec94e4482baad",
        "cva6-rv64": "97f1bbe8e100cb82bffa025e123d3dc5846a72c3c75d2a861434a7e76c2fd4da"}


def reconcile(result, prior, expected):
    for k in ("configuration_id", "population_sha256", "prior"):
        require(result[k] == prior[k], "foreign baseline")
    choices = [r for r in result["changes"] if r["initial_reason"] == TERNARY]
    require(encode(choices) == encode(prior["changes"]), "changed conditional")
    indices = keyed([r for r in result["changes"] if r["initial_reason"] == INDEX])
    require(len(indices)+len(choices) == len(result["changes"]) and indices.keys() == expected,
            "changed index population")
    return indices


def qualify(args, indices):
    design, root, ref = args[:3]
    pairs, source = cohort(root, ref)
    compiled = {k: v["rule"] for k, v in indices.items() if v["status"] == "compiled"}
    require(pairs.keys() == compiled.keys() and len(indices) == 66, "unexpected admission")
    refused = Counter(v["reason"] for v in indices.values() if v["status"] == "refused")
    require(sum(refused.values()) == 30 and INDEX not in refused, "unresolved initial barrier")
    links = register_links(design, root, ref, pairs)
    groups = {}
    for key, rule in sorted(compiled.items()):
        require((rule["instance"], rule["process"]) == key, "rule key")
        verify_link(links[key], source)
        values = projection(rule)
        common = {k: v for k, v in rule.items() if k != "instance"}
        fingerprint = digest([common, links[key], values])
        groups.setdefault(fingerprint, []).append(key)
    require(len(groups) == 1, "cannot share a proof across different rules")
    fingerprint, keys = next(iter(groups.items()))
    code = miter(source, projection(compiled[keys[0]]))
    with TemporaryDirectory() as work:
        proof = prove(Path(work), code)
        simulation = simulate(Path(work), source)
    return dict(keys=keys, specialization_sha256=fingerprint, link=links[keys[0]],
                source_sha256=sha256(source).hexdigest(), proof=proof, simulation=simulation,
                remaining=dict(refused))


def run(reports, root, stem, folder):
    prior = history(folder, stem)
    raw = (folder/"575.json").read_bytes()
    require(sha256(raw).hexdigest() == PINS[stem], "foreign H26b ledger")
    args, groups = inventory(reports, root, stem)
    result = experiment(args, groups, prior, {TERNARY: Guarded, INDEX: Indexed})
    expected = {(r["instance"], r["slot"]) for r in prior["processes"]
                if r["scope"] == "transfer" and r["first_refusal"] == INDEX}
    indices = reconcile(result, json.loads(raw), expected)
    memory = qualify(args, indices) if stem == "cva6-rv64" else None
    return dict(result, schema="h26_pipeline_v1", conditionals_sha256=PINS[stem], memory=memory)


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["scopes"])
