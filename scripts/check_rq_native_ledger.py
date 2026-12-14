"""Cross-check totals independently of ordinal joins."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.native_ledger import ledger
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json

INPUTS = "census ports positions slices domains packages residual types".split()


def check(reports, out):
    out.mkdir(parents=True)
    for stem in ("cv32e40p", "cva6-rv64"):
        name = stem+".json"
        data = {k: load(reports / ("rq-native-"+k) / name) for k in INPUTS}
        result = ledger(**data)
        counts = Counter()
        for family, group in result["families"].items():
            assert sum(g["count"] for g in group.values()) == data["census"]["families"][family]
            for status, g in group.items():
                if family == "connection":
                    counts["ports"] += g["count"]
                elif status in ("fixed", "literal"):
                    counts["fixed"] += g["count"]
                else:
                    counts[status.split("/")[0]] += g["count"]
        expected = (dict(ports=4108, fixed=105626, conditional=2680, refused=720, outside_two_contracts=160021)
                    if stem == "cva6-rv64" else
                    dict(ports=782, fixed=7907, conditional=17, refused=32, outside_two_contracts=14407))
        assert counts == expected and sum(counts.values()) == result["total"]
        print(stem, counts)
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
