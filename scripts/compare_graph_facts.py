"""Compare declaration/site identities only on the collision-free F4 fixture."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.export_graph_panel import validate
from scripts.parent_oracles import oracle
from scripts.parent_panel import manifest


def facts(modules, ports, sites):
    return dict(modules=set(modules), ports=set(ports), sites=set(sites))


def reference(tag, active):
    ref = oracle(tag)
    modules = set(ref["paths"].values()) if active else {Path(k).stem for k in manifest(tag)}
    sites = [(owner, name.split(".")[-1], child)
             for owner, child, name, _, enabled in ref["sites"]
             if not active or enabled in (None, tag)]
    require(len({s[:2] for s in sites}) == len(sites), "ambiguous oracle site")
    return facts(modules, [(m, n, d) for m in modules for n, d in
                           (("d", "input"), ("q", "output"))], sites)


def rtl(index):
    rows = {r["path"]: r for r in index["instances"]}
    require(len(rows) == len(index["instances"]), "duplicate instance")
    ports, sites = [], []
    directions = {"In": "input", "Out": "output"}
    for row in rows.values():
        for port in row["ports"]:
            ports.append((row["module"], port["name"], directions[port["direction"]]))
        if row["parent"] is not None:
            owner = rows[row["parent"]]["module"]
            sites.append((owner, row["name"], row["module"]))
    return facts((r["module"] for r in rows.values()), ports, sites), {
        k: r["module"] for k, r in rows.items()}


def kg(graph):
    nodes = dict(graph["nodes"])
    modules = [v["name"] for v in nodes.values() if v["kind"] == "module"]
    require(len(modules) == len(set(modules)), "ambiguous definition")
    ports, sites = [], []
    for src, dst, _, data in graph["edges"]:
        a, b = nodes[src], nodes[dst]
        if data["kind"] == "declares" and b["kind"] == "port":
            require(a["kind"] == "module", "port scope")
            ports.append((a["name"], b["name"], b["attrs"]["direction"]))
        if data["kind"] == "instantiates":
            require(a["kind"] == "instance" and b["kind"] == "module", "site scope")
            owner, _, label = a["qualified_name"].rpartition(".")
            require(owner in modules and label == a["name"], "site identity")
            sites.append((owner, label, b["name"]))
    return facts(modules, ports, sites)


def diff(observed, expected):
    return dict(common=sorted(observed & expected), missing=sorted(expected-observed),
                added=sorted(observed-expected))


def compare(row, tag):
    validate(row, tag)
    left, paths = rtl(row["rtlprep"]["index"])
    right = kg(row["kgraph"])
    expected = {"active": reference(tag, True), "syntax": reference(tag, False)}
    return dict(occurrences=diff(set(paths.items()), set(oracle(tag)["paths"].items())),
                overlap={k: diff(left[k], right[k]) for k in left},
                scores={arm: {scope: {k: diff(obs[k], ref[k]) for k in ref}
                               for scope, ref in expected.items()}
                        for arm, obs in (("rtlprep", left), ("kgraph", right))})


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())
    require(set(data) == {"0", "1"}, "panel")
    print(json.dumps({tag: compare(row, int(tag)) for tag, row in data.items()}, sort_keys=True))
