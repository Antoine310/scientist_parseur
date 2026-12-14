"""Check recovered member names directly against raw bytes."""
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_member_origin import recover
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def verify(result, ref, old, root):
    files = {}
    pending = {(p, r["slot"]): r["status"] for p, rows in old["items"].items() for r in rows
               if ref["instances"][p]["sites"][r["slot"]][0] == "member_access" and r["status"] != "matched"}

    def tail(loc):
        i, line, col = loc
        if i not in files:
            files[i] = (root / ref["files"][i]).read_bytes().split(b"\n")
        return files[i][line-1][col-1:]

    for path, rows in result["items"].items():
        for row in rows:
            assert pending.pop((path, row["slot"])) == row["previous"]
            if row["status"] == "refused":
                continue
            assert tail(row["dot"]).startswith(b".")
            assert tail(row["use"]) == row["name"].encode()+tail(row["end"])
            assert tail(row["declaration"]).startswith(row["name"].encode())
            if row["status"] == "macro":
                assert tail(row["call"]).startswith(b"`"+row["macro"].encode())
    assert not pending


def check(manifests, cv32, cv64, native, identifiers, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref, old = load(native / name), load(identifiers / name)
        result = recover(load_design(manifests / name), root, ref, old)
        verify(result, ref, old, root)
        assert result["totals"] == (dict(macro=123, direct=1773) if stem == "cva6-rv64" else {})
        print(stem, result["totals"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
