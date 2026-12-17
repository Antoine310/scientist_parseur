"""Offline context comparison at known sibling ports, without inference."""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re

from rtlprep.native_twoports import compose
from rtlprep.native_context import locations
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.check_local_writers import load
from scripts.check_rq_native_cost import tokenizer, RANK_SHA


def index(rows):
    table = {(r["instance"], r["slot"]): r for r in rows}
    require(len(table) == len(rows), "duplicate site")
    return table


def siblings(crossing, chains):
    rows = crossing["items"]
    for link in compose(crossing, chains)["items"]:
        if link["via"] is not None or not link["endpoint_pairs"] or link["returns_to_instance"]:
            continue
        first, last = rows[link["first"]], rows[link["second"]]
        if (first["direction"] == "Out" and last["direction"] == "In"
                and first["parent"] == last["parent"]):
            yield first, last


def select(pair, ports, writes):
    addresses, spans, signals = [], [], set()
    for row, role in zip(pair, ("writers", "readers"), strict=True):
        child = row["instance"]
        port = ports[child, row["slot"]]
        require(port["direction"] == row["direction"] and port["parent"] == row["parent"]
                and "refusal" not in port, "binding drift")
        signals.add(port["signal"])
        addresses.append((child, port["port"]))
        spans.append((port["source"], port["source"]))
        for slot in row[role]:
            item = writes[child, slot]
            require(item["family"] == "assignment" and item["status"] == "physical",
                    "missing physical assignment")
            spans.append(item["span"])
    require(len(signals) == 1, "signal drift")
    return tuple(addresses), locations(spans), signals.pop()


def lexical(files, names, radius):
    pattern = re.compile(r"(?<![a-zA-Z0-9_$])(?:"+"|".join(map(re.escape, names))+r")(?![a-zA-Z0-9_$])")
    points = set()
    for i, lines in files.items():
        for n, line in enumerate(lines, 1):
            if pattern.search(line):
                points.update((i, k) for k in range(max(1, n-radius), min(len(lines), n+radius)+1))
    return points


def context(files, paths, points):
    grouped = defaultdict(list)
    for i, n in sorted(points):
        require(1 <= n <= len(files[i]), "line out of bounds")
        grouped[paths[i]].append([n, files[i][n-1]])
    return grouped


def summary(samples, key):
    paired = [s for s in samples if not s["missing"][key]]
    costs = [s["tokens"][key] for s in paired]
    native = [s["tokens"]["rtlprep"] for s in paired]
    delta = [a-b for a, b in zip(costs, native, strict=True)]
    return dict(complete=len(paired), incomplete=len(samples)-len(paired),
                baseline=sum(costs), rtlprep=sum(native), saved=sum(delta),
                wins=sum(d > 0 for d in delta), ties=delta.count(0),
                losses=sum(d < 0 for d in delta))


def measure(root, crossing, ports, chains, delivery, enc):
    ids = {k: crossing[k] for k in ("configuration_id", "population_sha256")}
    require(all(report[k] == v for k, v in ids.items() for report in (ports, delivery)), "population")
    bindings, assignments = index(ports["items"]), index(delivery["items"])
    require(index(crossing["items"]).keys() == bindings.keys(), "port partition")
    paths = delivery["files"]
    require(len(paths) == len(set(paths)), "file aliases")
    files, samples, unique = {}, [], set()
    union = defaultdict(set)

    def cost(obj):
        return len(enc.encode_ordinary(json.dumps(obj, ensure_ascii=False, separators=(",", ":"))))

    @lru_cache(maxsize=32)
    def whole(indices):
        return context(files, paths, ((i, n) for i in indices for n in range(1, len(files[i])+1)))

    for pair in siblings(crossing, chains):
        address, required, signal = select(pair, bindings, assignments)
        indices = tuple(sorted({i for i, _ in required}))
        for i in indices:
            require(0 <= i < len(paths), "file index")
            if i not in files:
                name = paths[i]
                files[i] = source_bytes(root, name, delivery["checksums"][name]).decode().splitlines()
        selected = {i: files[i] for i in indices}
        names = [name for _, name in address]
        query = ["Identify the common net. Cite both bindings and assignments writing the output "
                 "or reading the input. Report uncertainty.", address]
        unique.add(required)
        points = {"rtlprep": set(required), "lexical": lexical(selected, names, 0),
                  "radius2": lexical(selected, names, 2)}
        tokens = {"full": cost([query, whole(indices)])}
        missing = {"full": 0}
        for key, group in points.items():
            tokens[key] = cost([query, context(files, paths, group)])
            missing[key] = len(points["rtlprep"]-group)
            union[key].update(group)
        samples.append(dict(address=address, signal=signal, required=required,
                            tokens=tokens, missing=missing))
    require(len(samples) == len({s["address"] for s in samples}), "duplicate address")
    dedup = {key: cost(context(files, paths, group)) for key, group in union.items()}
    dedup["full"] = cost(whole(tuple(sorted(files))))
    return dict(**ids, rank_sha256=RANK_SHA, files=paths, samples=samples,
                physical_sets=len(unique), deduplicated_context_tokens=dedup,
                paired={k: summary(samples, k) for k in ("full", "lexical", "radius2")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "crossings", "ports", "chains", "delivery", "ranks"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = measure(args.root, load(args.crossings), load(args.ports), load(args.chains),
                     load(args.delivery),
                     tokenizer(args.ranks))
    print(json.dumps(result, sort_keys=True))
