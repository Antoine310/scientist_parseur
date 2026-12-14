"""Check exact native ordinals and independently read identifier bytes."""
from pathlib import Path
import json
import re
import sys

from rtlprep.manifest import load_design
from rtlprep.native_identifiers import identifiers, FAMILIES
from scripts.check_local_writers import load


def verify(ref, result, root):
    files = {}
    for path, block in ref["instances"].items():
        rows = result["items"].get(path, [])
        assert [r["slot"] for r in rows] == [i for i, site in enumerate(block["sites"]) if site[0] in FAMILIES]
        for row in rows:
            if row["status"] != "matched":
                continue
            family, _, anchor = block["sites"][row["slot"]]
            if family != "member_access":
                assert row["declaration"] == anchor
            else:
                assert row["dot"] < row["use"]
            for key in (("declaration", "dot", "use") if family == "member_access" else ("declaration",)):
                i, line, col = row[key]
                if i not in files:
                    files[i] = (root / ref["files"][i]).read_bytes().split(b"\n")
                raw = files[i][line-1][col-1:]
                token = re.match(rb"[a-zA-Z_][a-zA-Z0-9_$]*|\.", raw)
                assert token and token.group().decode() == ("." if key == "dot" else row["name"])


def check(manifests, cv32, cv64, native, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = identifiers(load_design(manifests / name), root, ref)
        verify(ref, result, root)
        assert result["totals"]["matched"] == (25671 if stem == "cva6-rv64" else 2639)
        print(stem, result["totals"])
        encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(encoded) <= 16*1024*1024
        (out / name).write_bytes(encoded)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
