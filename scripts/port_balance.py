"""Reconcile per-instance price receipts without pooling different scopes."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require

MODES = {"R2", "R3", "R4", "R5", "R6", "R9"}


def validate(item, p):
    n, refused = item["count"], item["refused"]
    sent, lost = p["delivered"], p["omitted"]
    require(sent + lost == n and min(sent, lost) >= 0 and
            0 <= p["refused"] <= refused <= n and
            0 <= sent-p["refused"] <= n-refused, "partition")
    require((sent == 0) == (p["sent"] is None) and
            (not sent or 0 < p["sent"]["tokens"] <= 2048) and
            (lost == 0) == (p["full"]["tokens"] <= 2048) and
            (lost or p["full"] == p["sent"]), "budget")


def balance(doc, expected):
    items = list(doc["instances"].values())
    require(doc["budget"] == 2048 and doc["tokenizer"] == "cl100k_base", "protocol")
    counts = len(items), sum(i["count"] for i in items), sum(i["refused"] for i in items)
    require(counts == expected and all(set(i["prices"]) == MODES for i in items), "denominator")
    result = {}
    for mode in sorted(MODES):
        receipts = [i["prices"][mode] for i in items]
        for item, p in zip(items, receipts):
            validate(item, p)
        deltas = [p["full"]["tokens"]-i["prices"]["R2"]["full"]["tokens"]
                  for i, p in zip(items, receipts)]
        result[mode] = dict(full_tokens=sum(p["full"]["tokens"] for p in receipts),
                            fewer=sum(d < 0 for d in deltas), equal=deltas.count(0),
                            more=sum(d > 0 for d in deltas),
                            sent_tokens=sum(p["sent"]["tokens"] for p in receipts if p["sent"]),
                            bindings=sum(p["delivered"]-p["refused"] for p in receipts),
                            refusals=sum(p["refused"] for p in receipts),
                            omitted=sum(p["omitted"] for p in receipts))
    return dict(projection=doc["projection"], instances=counts[0], ports=counts[1],
                refused=counts[2], modes=result)


def run(root):
    def read(name):
        return json.loads((root/(name+".json")).read_bytes())

    profiles = read("prices")
    require(set(profiles) == {"0", "1"}, "panel")
    result = {}
    for key, doc in profiles.items():
        require(doc["scope"]["profile"] == int(key), "panel swap")
        result["panel"+key] = balance(doc, (13, 26, 0))
    for stem, expected in [("cv32e40p", (23, 782, 22)), ("cva6-rv64", (403, 4108, 943))]:
        doc = read(stem)
        require(doc["scope"]["design"] == stem and sum(doc["refusals"].values()) == expected[2],
                "design or refusal drift")
        result[stem] = balance(doc, expected)
    return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True))
