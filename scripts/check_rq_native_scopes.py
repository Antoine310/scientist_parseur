"""Reconcile local dependency receipts against native populations."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_scopes import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, writes, branches, processes, chains, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = build(load_design(manifests/name), root, load(native/name), load(writes/name), load(branches/name),
                     load(processes/name), load(chains/name))
        print(stem, data["totals"])
        expected = (114, 237) if stem == "cv32e40p" else (6, 6)
        assert data["totals"] == dict(resolved=expected[0], links=expected[1])
        raw = encode(data)
        assert len(raw) <= 32*1024*1024
        (out/name).write_bytes(raw)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
