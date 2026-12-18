"""Preserve native graphs, including parallel edges and incomplete locations."""
from collections import Counter
import json
from rtlprep.native_ledger import require
from pathlib import Path
import sys

from scripts.graph_inventory import inventory
from scripts.parent_engines import execute
from scripts.parent_panel import manifest


def validate(row, tag):
    require(row["files"] == manifest(tag), "profile drift")
    kg = row["kgraph"]
    nodes = dict(kg["nodes"])
    require(nodes and len(nodes) == len(kg["nodes"]), "node identity")
    require(not kg["errors"], "upstream diagnostics")
    keys = set()
    for a, b, key, edge in kg["edges"]:
        require(a in nodes and b in nodes and (a, b, key) not in keys, "edge identity")
        keys.add((a, b, key))
        require(0 <= edge["confidence"] <= 1, "confidence")
    graph = row["rtlprep"]["graph"]
    index = row["rtlprep"]["index"]
    require(index["source_fingerprint"] == graph["source_fingerprint"]
            and index["top"] == graph["top"] == "fabric", "graph binding")
    signals = set(graph["nodes"])
    require(len(signals) == len(graph["nodes"]) and all(
        e["source"] in signals and e["target"] in signals for e in graph["edges"]), "signal identity")
    return dict(kinds=Counter(n["kind"] for n in nodes.values()),
                relations=Counter(e["kind"] for *_, e in kg["edges"]),
                rtlprep_nodes=len(signals), dependencies=Counter(e["kind"] for e in graph["edges"]))


def run(upstream, lib):
    inventory(upstream)
    panels = {str(tag): dict(files=manifest(tag),
                           rtlprep=execute("rtlprep", tag, upstream, lib, graph=True),
                           kgraph=execute("kgraph", tag, upstream, lib, graph=True))
            for tag in (0, 1)}
    for tag, row in panels.items():
        row["inventory"] = validate(row, int(tag))
    return panels


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True))
