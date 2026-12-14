"""Reconcile local dependency receipts against native populations."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_chains import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, writes, branches, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = build(load_design(manifests/name), root, load(native/name), load(writes/name), load(branches/name))
        print(stem, data["totals"])
        expected = ((4169, 3800, 2833, 2768, 2115, 1731, 3809, 114) if stem == "cv32e40p"
                    else (21771, 19644, 6861, 11856, 26402, 4699, 9782, 6))
        keys = ("assignments", "body", "targets", "edges", "paths", "guarded", "links", "disagreements")
        assert tuple(data["totals"][k] for k in keys) == expected
        raw = encode(data)
        assert len(raw) <= 32*1024*1024
        (out/name).write_bytes(raw)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
