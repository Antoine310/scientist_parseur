"""Reconcile local order pairs against the process and target inventories."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_precedence import build
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for name, root in (("cv32e40p.json", cv32), ("cva6-rv64.json", cv64)):
        ref, writes, procs, chains, scopes = (load(reports/("rq-native-"+k)/name)
            for k in ("census", "writes", "processes", "chains", "scopes"))
        result = build(load_design(manifests/name), root, ref, writes, procs, chains, scopes)
        expected = 0
        for path, block in chains["items"].items():
            owners = dict(procs["relations"].get(path, []))
            groups = Counter((owners[i], t) for i, t in block["targets"] if owners.get(i) is not None)
            expected += sum(n*(n-1)//2 for n in groups.values())
        assert len(result["items"]) == expected == len({
            (r["instance"], *r["sites"]) for r in result["items"]})
        raw = encode(result)
        assert len(raw) <= 32*1024*1024
        print(name, expected, result["totals"])
        (out/name).write_bytes(raw)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
