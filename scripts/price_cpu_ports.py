"""Reconcile native ports with downstream records before measuring the projection."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from rtlprep.representation import digest, project
from scripts.price_port_views import compare, price

EXPECTED = {"cv32e40p": (782, 760, 23, 5), "cva6-rv64": (4108, 3165, 403, 88)}


def reconcile(data, ledger):
    for key in ("configuration_id", "population_sha256"):
        require(data[key] == ledger[key], "configuration drift")
    require(len(data["items"]) == len(ledger["items"]), "population drift")
    for item, ref in zip(data["items"], ledger["items"]):
        require(encode({k: item[k] for k in ref}) == encode(ref)
                and ("refusal" in ref) == (item["status"] == "excluded")
                and ("signal" in ref) == ("signal" in item), "port drift")


def build(stem, data, ledger, root):
    reconcile(data, ledger)
    names = data["files"]
    require(sorted(data["checksums"]) == names, "source manifest")
    files = {f: source_bytes(root, f, data["checksums"][f]).decode() for f in names}
    lines = {k: v.splitlines() for k, v in files.items()}
    rows = []
    for r in data["items"]:
        source = excerpt = None
        if r["source"] is not None:
            i, line, col = r["source"]
            require(0 <= i < len(names) and 0 < line <= len(lines[names[i]]), "locator")
            source = [names[i], line, col]
            excerpt = lines[names[i]][line-1]
        record = {k: r.get(k) for k in ("instance", "parent", "port", "direction", "slot",
                                        "signal", "refusal", "width", "signed", "four_state")}
        rows.append(dict(record, source=source, excerpt=excerpt, selection=None))
    totals = (len(rows), sum(bool(r["signal"]) for r in rows), len({r["instance"] for r in rows}),
              sum(r["source"] is None for r in rows))
    require(totals == EXPECTED[stem], "unexpected denominator")
    scope = dict(design=stem, configuration=data["configuration_id"],
                 manifest=digest(data["checksums"]), level="direct_ports")
    return project(scope, rows), files


def report(stem, data, ledger, root, enc):
    doc, files = build(stem, data, ledger, root)
    result = compare(enc, doc)
    result["R0"] = price(enc, encode(files))
    result["refusals"] = Counter(r["refusal"] for r in doc["records"] if r["refusal"])
    # Oracle-assisted baseline. Charge whole containing files, never invent a missing locator.
    targets = {p: set() for p in result["instances"]}
    for r in doc["records"]:
        if r["source"]:
            targets[r["instance"]].add(r["source"][0])
    groups = {}
    for path, target in targets.items():
        key = digest(sorted(target))
        if key not in groups:
            groups[key] = dict(files=sorted(target),
                               price=price(enc, encode({f: files[f] for f in target})) if target else None)
        result["instances"][path]["target"] = key
    result["R1_by_site"] = groups
    return result


if __name__ == "__main__":
    stem, data, ledger, root, ranks = sys.argv[1:]
    print(json.dumps(report(stem, json.loads(Path(data).read_bytes()),
                            json.loads(Path(ledger).read_bytes()), root,
                            tokenizer(Path(ranks))), sort_keys=True))
