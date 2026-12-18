"""Bind the public relay experiment to the Q7 source and local decisions."""
import json

from rtlprep.guard_table import extract
from rtlprep.native_ledger import require
from scripts.q7_transfer import snapshot


def run():
    data = snapshot("relay", single_edge=True)
    records = {}
    for path, expected in (("relay.a", [(3, "take"), (4, "clear")]),
                           ("relay.c", [(17, "send")])):
        rec = extract(data, path, "y")
        decision = rec["decision"]
        require(sorted((t["at"][1], t["predicate"][0]) for t in decision["tests"].values())
                == expected and rec["timing"]["events"][0][:2] == ["posedge", "clk"],
                "source decision drift")
        records[path] = rec
    ports = {r["instance"]+"."+r["port"]: r["signal"] for r in data["items"]}
    return dict(files=data["checksums"], config=data["configuration_id"], records=records,
                ports=ports, transform=data["facts"]["relay.b"])


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
