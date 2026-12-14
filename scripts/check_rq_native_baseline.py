"""Publish compact machine-readable conservation measurements."""
from pathlib import Path
import sys

from rtlprep.native_baseline import baseline
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json

INPUTS = "census ledger fidelity identifiers constructs processes macro".split()


def check(reports, out):
    out.mkdir(parents=True)
    for stem in ("cv32e40p", "cva6-rv64"):
        name = stem+".json"
        data = {k: load(reports / ("rq-native-"+k) / name) for k in INPUTS}
        result = baseline(**data)
        for group in result["families"].values():
            assert sum(v["count"] for v in group["statuses"].values()) == group["total"]
        assert result["total"] == (273155 if stem == "cva6-rv64" else 23145)
        print(stem, result["total"], len(result["families"]))
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
