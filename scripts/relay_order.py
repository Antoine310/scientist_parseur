"""Line-based priority oracle for the public single-writer relay fixture."""
import json
from pathlib import Path
import sys

from rtlprep.guard_table import truth_table
from rtlprep.native_ledger import require


def check(data):
    out = {}
    for path, record in data["records"].items():
        table = truth_table(record)
        writes = record["decision"]["writes"]
        for bits, row in table["rows"].items():
            env = dict(zip(table["names"], map(int, bits)))
            if path == "relay.a":
                expected = ([3] if env["take"] else []) + ([4] if env["clear"] else [])
            else:
                expected = [17] if env["send"] else []
            lines = [writes[str(k)]["span"][0][1] for k in row["ordered"]]
            require(lines == expected, "source order")
        out[path] = table
    return out


if __name__ == "__main__":
    data = json.loads((Path(sys.argv[1])/"rq-o8-views/relay-map.json").read_bytes())
    print(json.dumps(check(data), sort_keys=True))
