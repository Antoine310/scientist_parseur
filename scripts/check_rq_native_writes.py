"""Reconcile receipt ordinals and pin approved populations."""
from pathlib import Path
import json
import sys

from rtlprep.manifest import load_design
from rtlprep.native_spans import assignment, project
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, out, *, families=("assignment",),
          describe=assignment, schema="native_write_spans_v1", expected=None):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = project(load_design(manifests / name), root, ref, families, describe, schema)
        for path, block in ref["instances"].items():
            assert [r["slot"] for r in result["items"].get(path, [])] == [
                i for i, site in enumerate(block["sites"]) if site[0] in families]
        print(stem, result["totals"])
        if expected is not None:
            assert result["totals"]["matched"] == expected[stem]
        data = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(data) <= 32*1024*1024
        (out / name).write_bytes(data)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]), expected={"cv32e40p": 3800, "cva6-rv64": 19644})
