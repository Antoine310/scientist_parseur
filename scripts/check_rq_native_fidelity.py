"""Check the frozen native measurement denominators."""
from pathlib import Path
import sys

from rtlprep.native_fidelity import reconcile, SCOPES
from scripts.check_local_writers import load
from scripts.check_slice_writers import write_json


def check(cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        data = {k: load(reports / ("rq-native-"+k) / name) for k in ("census", "ledger", "anchors", *SCOPES)}
        result = reconcile(root, data.pop("census"), **data)
        expected = (111457, 107755, 48564) if stem == "cva6-rv64" else (9909, 9529, 4498)
        counts = result["families"].values()
        assert (sum(sum(c.values()) for c in counts), sum(c["matched"] for c in counts),
                sum(result["other_families"].values())) == expected
        physical = (126396, 29056) if stem == "cva6-rv64" else (37591, 9285)
        assert (result["physical"]["covered"], result["physical"]["also_anchored"]) == physical
        print(stem, result["physical"], result["other_families"])
        write_json(out / name, result)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
