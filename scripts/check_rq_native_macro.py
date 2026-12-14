"""Verify recovered events and associated process headers."""
import json
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_macro_events import recover
from scripts.check_local_writers import load


def verify(result, previous):
    rows = {(p, r["slot"]): r for p, group in result["items"].items() for r in group}
    assert len(rows) == sum(map(len, result["items"].values()))
    assert {k: v["previous"] for k, v in rows.items()} == {
        (p, r["slot"]): r["status"] for p, group in previous["items"].items()
        for r in group if r["status"] != "matched"}
    for path, pairs in previous["relations"].items():
        for child, parent in pairs:
            event = rows.get((path, child))
            if event and event["status"] in ("explicit", "default"):
                proc = rows[path, parent]
                assert proc["status"] == "header"
                assert all(proc[k] == event[k] for k in ("macro", "call"))
                assert proc["definition"] < event["definition"]


def check(manifests, cv32, cv64, native, processes, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        previous = load(processes / name)
        result = recover(load_design(manifests / name), root, load(native / name), previous)
        verify(result, previous)
        expected = (dict(matched=268, unresolved=21, header=140, explicit=34, default=244)
                    if stem == "cva6-rv64" else dict(unresolved=1))
        assert result["totals"] == expected
        print(stem, result["totals"])
        (out / name).write_text(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
