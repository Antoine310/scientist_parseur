"""Cross-check iteration identities against #395 residuals."""
from pathlib import Path
import json
import sys

from rtlprep.manifest import load_design
from rtlprep.native_constructs import constructs, FAMILIES
from scripts.check_local_writers import load


def verify(result, ref, identifiers):
    assert all(result[k] == ref[k] == identifiers[k] for k in ("population_sha256", "configuration_id"))
    for path, block in ref["instances"].items():
        sites = block["sites"]
        rows = result["items"].get(path, [])
        assert [r["slot"] for r in rows] == [i for i, site in enumerate(sites) if site[0] in FAMILIES]
        links = result["links"].get(path, [])
        assert sorted(r["iteration"] for r in links) == [
            i for i, site in enumerate(sites) if site[0] == "generate_iteration"]
        assert sorted(r["parameter"] for r in links) == [
            r["slot"] for r in identifiers["items"].get(path, []) if r["status"] == "implicit_parameter"]
        assert len({(r["loop"], r["index"]) for r in links}) == len(links)
        for r in links:
            assert sites[r["loop"]][0] == "generate_loop" and r["loop"] < r["iteration"] < r["parameter"]


def check(manifests, cv32, cv64, native, identifiers, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = constructs(load_design(manifests / name), root, ref)
        verify(result, ref, load(identifiers / name))
        assert result["totals"]["matched"] == (15074 if stem == "cva6-rv64" else 1312)
        print(stem, result["totals"])
        encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(encoded) <= 32*1024*1024
        (out / name).write_bytes(encoded)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
