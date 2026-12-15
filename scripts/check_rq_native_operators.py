"""Partition all operator ordinals and measure physical ambiguity."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_operators import operators
from scripts.check_local_writers import load


def check(manifests, cv32, cv64, native, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = operators(load_design(manifests / name), root, ref)
        before, after = Counter(), Counter()
        for path, block in ref["instances"].items():
            rows = result["items"].get(path, [])
            assert [r["slot"] for r in rows] == [i for i, site in enumerate(block["sites"])
                                                 if site[0] in ("binary_operator", "unary_operator")]
            for row in rows:
                if row["status"] == "matched":
                    family, _, loc = block["sites"][row["slot"]]
                    if loc:
                        before[path, family, tuple(loc)] += 1
                    after[path, family, tuple(row["location"])] += 1
        result["unique_among_matches"] = [sum(v == 1 for v in c.values()) for c in (before, after)]
        expected = ({"matched": 4380} if stem == "cv32e40p" else
                    {"matched": 80229, "no_operator_syntax": 25, "non_file_token": 510})
        assert result["totals"] == expected
        print(stem, result["totals"], result["unique_among_matches"])
        data = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(data) <= 16*1024*1024
        (out / name).write_bytes(data)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
