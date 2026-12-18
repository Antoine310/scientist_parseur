"""Private, read-only extension of the unchanged 7E package verifier."""
from collections import defaultdict
from hashlib import sha256
import json

from rtlprep.native_ledger import require
from scripts.verify_rq3_reserve import COMMON, inventory, parse_json, read_file


def records(root):
    for group in sorted(p for p in root.iterdir() if p.name not in COMMON):
        yield (read_file(group/"target.sv"), parse_json(read_file(group/"questions.json")),
               parse_json(read_file(group/"oracle.json")))


def profile(source):
    markers = [b"parameter bit MODE = 1'b0", b"parameter bit MODE = 1'b1"]
    require(sum(source.count(x) for x in markers) == 1, "configuration marker")
    mode = int(markers[1] in source)
    return source.replace(markers[mode], markers[0]), mode


def signature(tasks):
    known = [r for r in tasks if r["initial"] is not None and len(r["steps"]) == 1]
    require(len(known) == 2, "pair size")
    x, y = known
    a, b = x["steps"][0], y["steps"][0]
    require(x["initial"] == y["initial"] and a["d"] == b["d"]
            and {a["a"]+a["b"], b["a"]+b["b"]} == {1, 2}, "command contrast")
    return [(t["initial"], t["steps"]) for t in tasks]


def paired(rows):
    groups = defaultdict(dict)
    tables = set()
    for source, tasks, oracle in rows:
        key, mode = profile(source)
        require(mode not in groups[key], "repeated configuration")
        groups[key][mode] = signature(tasks)
        tables.add(tuple(oracle["table"]))
    require(len(groups) == 4 and len(tables) == 8, "family or table collision")
    for pair in groups.values():
        require(set(pair) == {0, 1} and pair[0] == pair[1], "unpaired stimuli")


def commitment(root):
    receipt = inventory(root)
    paired(records(root))
    return dict(receipt, schema="o8h_v1", families=4, configurations=8)


def verify_both(legacy, extension, expected):
    from scripts.verify_rq3_reserve import RECEIPT, verify

    verify(legacy, parse_json(RECEIPT.read_bytes()))
    receipt = commitment(extension)
    require(json.dumps(receipt, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "extension receipt")
    sources, tables, ids = set(), set(), set()
    for root in (legacy, extension):
        for buf, tasks, oracle in records(root):
            sources.add(sha256(buf).hexdigest())
            tables.add(tuple(oracle["table"]))
            ids.update(t["id"] for t in tasks)
    require((len(sources), len(tables), len(ids)) == (16, 16, 64), "cross-stratum collision")
    return receipt
