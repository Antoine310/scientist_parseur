"""Reconcile port bindings on the closed F4 grammar, never general HDL equivalence."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.compare_graph_facts import diff, reference
from scripts.export_graph_panel import validate
from scripts.parent_oracles import oracle


def expected(tag, active):
    sites = reference(tag, active)["sites"]
    result = set()
    for owner, name, child in sites:
        actual = {"d": "d", "q": "q"}
        if owner == "fabric":
            actual["q"] = "q[%d]" % ["a", "b", "c", "s", "bank", "fixed_path"].index(name)
        if owner == "pair_lane":
            actual[{"head": "q", "tail": "d"}[name]] = "mid"
        for port, value in actual.items():
            result.add((owner, name, child, port, value))
    return result


def external(graph):
    nodes = dict(graph["nodes"])
    bindings, overrides = [], []
    for src, dst, _, data in graph["edges"]:
        if data["kind"] not in ("connects", "parameterizes"):
            continue
        instance, formal = nodes[src], nodes[dst]
        owner, label = instance["qualified_name"].split(".")
        target, port = formal["qualified_name"].split(".")
        attrs = data["attrs"]
        require(instance["kind"] == "instance" and instance["attrs"]["target"] == target
                and label == instance["name"] and formal["name"] == port, "foreign formal")
        if data["kind"] == "connects":
            require(formal["kind"] == "port" and attrs["port_name"] == port, "port")
            bindings.append((owner, label, target, port, attrs["expr_text"]))
        else:
            require(formal["kind"] == "parameter" and attrs["param_name"] == port, "parameter")
            overrides.append((owner, label, target, port, attrs["value_text"]))
    require(len(set(bindings)) == len(bindings), "duplicate connection")
    return set(bindings), sorted(overrides)


def bind_selectors(edges, selections):
    """Match only unambiguous single output writes on this one-site-per-line panel."""
    def address(loc, signal):
        return loc["file"], loc["line"], signal

    candidates = Counter(address(e["location"], e["target"]) for e in edges
                         if e["kind"] == "port_output")
    joined = {}
    for row in selections:
        key = address(row["source"], row["signal"])
        sel = row["selection"]
        require(candidates[key] == 1 and key not in joined and row["role"] == "write"
                and row["signal"].rpartition(".")[0] == row["context"]
                and sel["kind"] == "bit" and type(sel["index"]) is int, "unsafe selector join")
        joined[key] = sel["index"]
    return joined


def internal(export, tag):
    graph = export["graph"]
    instances = {r["path"]: r for r in export["index"]["instances"]}
    require({k: r["module"] for k, r in instances.items()} == oracle(tag)["paths"], "instance drift")
    joined = bind_selectors(graph["edges"], graph["static_selections"])
    result = []
    for edge in graph["edges"]:
        if edge["kind"] not in ("port_input", "port_output"):
            continue
        output = edge["kind"] == "port_output"
        parent, actual = edge["target" if output else "source"].rsplit(".", 1)
        path, port = edge["source" if output else "target"].rsplit(".", 1)
        item = instances[path]
        loc = edge["location"]
        require(item["parent"] == parent and (port, output) in (("q", True), ("d", False))
                and all(item["source"][k] == loc[k] for k in ("file", "line")), "site drift")
        key = (loc["file"], loc["line"], edge["target"])
        suffix = f"[{joined[key]}]" if output and key in joined else ""
        result.append((path, instances[parent]["module"], item["name"], item["module"],
                       port, actual, actual+suffix))
    require(len({(r[0], r[4]) for r in result}) == len(result) == 26, "binding population")
    return result


def analyze(row, tag):
    validate(row, tag)
    bindings = internal(row["rtlprep"], tag)
    base = {(*r[1:5], r[5]) for r in bindings}
    resolved = {(*r[1:5], r[6]) for r in bindings}
    syntax, overrides = external(row["kgraph"])
    expected_active = expected(tag, True)
    return dict(occurrences=sorted(bindings), rtl_edges=diff(base, expected_active),
                rtl_with_selections=diff(resolved, expected_active),
                kgraph=diff(syntax, expected(tag, False)), overlap=diff(resolved, syntax),
                parameter_text=overrides)


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())
    require(set(data) == {"0", "1"}, "panel")
    print(json.dumps({tag: analyze(row, int(tag)) for tag, row in data.items()}, sort_keys=True))
