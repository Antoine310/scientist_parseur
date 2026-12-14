"""Reconcile native visits against pinned elaborations and the #373 census."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.capture_omissions import at
from rtlprep.completeness_delta import snapshot
from rtlprep.instance_identity import instance_catalog
from rtlprep.manifest import load_design
from rtlprep.native_census import census
from scripts.check_cva6_core_filelist import compare, expected_inventory
from scripts.check_cva6_core_elaboration import CONFIG64
from scripts.check_local_writers import inputs, load
from scripts.check_native_cpu_hierarchy import verify_cva6
from scripts.check_rq_core import POPULATION


def calibration(report, ast, native):
    owners = instance_catalog(ast)
    expected, observed = Counter(), Counter()
    for row in snapshot(report).values():
        if row["instance_ast_path"] is None:
            continue
        path = owners[id(at(ast, row["instance_ast_path"]))][0]
        src = row["source"]
        loc = (src["file"], src["line"], src["column"]) if src else None
        expected[path, row["family"], loc] += 1
    for path, block in native["instances"].items():
        for family, _, src in block["sites"]:
            loc = (native["files"][src[0]], *src[1:]) if src else None
            observed[path, family, loc] += 1
    if expected != observed:
        raise ValueError("different instance, family or source multiplicity")
    return sum(observed.values())


def check(manifests, reference, cv32, cv64, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        manifest = manifests / f"{stem}.json"
        hierarchy = load(manifests / (stem + "-native") / "rtl_hierarchy.json")
        if stem == "cva6-rv64":
            compare(manifest, root, expected_inventory(root, CONFIG64))
            verify_cva6(hierarchy, root)
        data = census(load_design(manifest), root)
        assert data["source_fingerprint"] == hierarchy["source_fingerprint"]
        assert {k: v["module"] for k, v in data["instances"].items()} == {
            r["path"]: r["module"] for r in hierarchy["instances"]}
        if stem == "cv32e40p":
            ast, report, _, _ = inputs(reference)
            assert report["reference_population_sha256"] == POPULATION
            assert calibration(report, ast, data) == data["total"] == 23145
        else:
            assert data["total"] == 273155
            for key, n in dict(instance=404, port=4121, connection=4108, assignment=21771,
                               process=1162, signal_event=982, binary_operator=76823,
                               conversion=72371).items():
                assert data["families"][key] == n
            assert data["population_sha256"] == census(load_design(manifest), root)["population_sha256"]
        encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        if len(encoded) > 32*1024*1024:
            raise ValueError("native census publication budget")
        (out / f"{stem}.json").write_bytes(encoded)
        print(stem, data["total"], len(encoded), data["population_sha256"])


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
