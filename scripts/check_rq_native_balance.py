"""Build the per-family balance without merging evidence levels."""
from pathlib import Path
import sys

from rtlprep.native_balance import balance
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def check(reports, out):
    out.mkdir(parents=True)
    for name in ("cv32e40p.json", "cva6-rv64.json"):
        data = balance(*(load(reports/("rq-native-"+k)/name)
                         for k in ("census", "baseline", "delivery", "adapters", "crossings")))
        expected = (23145, 27, 3811) if name.startswith("cv32") else (273155, 29, 20487)
        assert (data["total"], len(data["families"]), data["families"]["assignment"]["body_delivery"]["total"]) == expected
        print(name, expected)
        (out/name).write_bytes(encode(data))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
