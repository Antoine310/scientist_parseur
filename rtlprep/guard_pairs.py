"""Conjunction of direct guards under a common stable binary sample."""
from itertools import product

from .capture_omissions import at
from .completeness_delta import snapshot
from .instance_identity import instance_catalog
from .slice_conflicts import intersections
from .slice_writers import inventory
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def direct_guard(ast, rows, site, catalog, resolver, types):
    if not site["process"]:
        return None
    proc = rows[site["process"]]["ast_path"]
    row = rows[site["id"]]
    body = at(ast, proc)["body"]
    path = proc + "/body/stmt"
    stmt = body.get("stmt", {})
    if body["kind"] != "Timed":
        return None
    if stmt.get("blockKind") == "Sequential" and stmt["body"]["kind"] == "List":
        prefix = path + "/body/list/"
        if not row["ast_path"].startswith(prefix):
            return None
        index = row["ast_path"][len(prefix):].split("/")[0]
        if not index.isdecimal():
            return None
        path = prefix + index
        stmt = at(ast, path)
    conditions = stmt.get("conditions", [])
    if (row["ast_path"] != path + "/ifTrue/expr" or stmt.get("kind") != "Conditional"
            or stmt.get("check") != "None" or len(conditions) != 1 or set(conditions[0]) != {"expr"}):
        return None
    expr = conditions[0]["expr"]
    invert = expr["kind"] == "UnaryOp" and expr["op"] == "LogicalNot"
    leaf = expr["operand"] if invert else expr
    owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
    name = resolver.resolve_exact(owner, leaf)
    if name and types.get(name) == leaf["type"] and leaf["type"] in ("logic", "bit"):
        return dict(signal=name, level=int(not invert))
    return None


def analyze(ast, report, index):
    rows = snapshot(report)
    pop = inventory(ast, report, index)
    pairs = intersections(pop)
    context = instance_catalog(ast), SignalResolver(ast, index), raw_layouts(index)
    guards = {r["id"]: direct_guard(ast, rows, r, *context) for r in pop["items"]}
    for pair in pairs:
        predicates = [guards[k] for k in pair["sites"]]
        if pair["relation"] not in ("same_process", "cross_process") or None in predicates:
            pair["conjunction"] = "unassessed"
            continue
        names = sorted({p["signal"] for p in predicates})
        witnesses = []
        for bits in product((0, 1), repeat=len(names)):
            sample = dict(zip(names, bits))
            if all(sample[p["signal"]] == p["level"] for p in predicates):
                witnesses.append(sample)
        pair.update(conjunction="satisfiable" if witnesses else "exclusive", witnesses=witnesses)
    return dict(pop, configuration_id=report["configuration_id"], guards=guards, pairs=pairs,
                assumption="same stable binary sample, no event or reachability inference")
