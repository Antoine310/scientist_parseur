"""Structural overlap and a separate process-local, ordered bit update."""
from itertools import combinations

from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .slice_writers import inventory
from .symbols import SignalResolver
from .typed_layout import raw_layouts
from .vector_transitions import word


def intersections(population):
    items = population["items"]
    require(len(items) <= 256, "pair_budget")
    pairs = []
    for a, b in combinations(items, 2):
        if a["target"] and b["target"] and a["target"] != b["target"]:
            continue
        row = dict(sites=[a["id"], b["id"]], relation="unknown")
        if a["status"] == b["status"] == "located":
            bits = sorted(set(a["bits"]) & set(b["bits"]))
            same = a["process"] == b["process"]
            row.update(bits=bits, relation=("same_process" if same else "cross_process") if bits else "disjoint")
        pairs.append(row)
    return pairs


def ordered(ast, report, index, process):
    """Compile one sequential list of independent ifs. No external writer arbitration."""
    rows = snapshot(report)
    sites = {rows[r["id"]]["ast_path"]: r for r in inventory(ast, report, index)["items"]
             if r["process"] == process}
    require(sites and all(r["status"] == "located" for r in sites.values()), "unknown_coordinates")
    row = rows[process]
    owner = instance_catalog(ast)[id(at(ast, row["instance_ast_path"]))][0]
    resolver, types = SignalResolver(ast, index), raw_layouts(index)

    def signal(expr, size):
        name = resolver.resolve_exact(owner, expr)
        require(expr.get("kind") == "NamedValue" and name and types.get(name) == expr["type"]
                and 1 <= size <= 64 and width(integral_shape(expr["type"])) == size, "signal_shape")
        return name

    path = row["ast_path"]
    proc = at(ast, path)
    body = proc["body"]
    block = body.get("stmt", {})
    seq = block.get("body", {})
    require(proc["procedureKind"] in ("Always", "AlwaysFF") and body["kind"] == "Timed"
            and block.get("blockKind") == "Sequential" and seq.get("kind") == "List"
            and len(seq["list"]) == len(sites), "not_direct_sequence")
    steps = []
    for i, cond in enumerate(seq["list"]):
        conditions = cond.get("conditions", [])
        require(cond["kind"] == "Conditional" and cond.get("check") == "None" and "ifFalse" not in cond
                and len(conditions) == 1 and set(conditions[0]) == {"expr"}, "not_simple_if")
        site = sites.get(f"{path}/body/stmt/body/list/{i}/ifTrue/expr")
        require(site is not None, "not_direct_nba")
        assignment = cond["ifTrue"]["expr"]
        require(not assignment.get("timingControl") and not assignment.get("op"), "not_plain_nba")
        steps.append(dict(site=site["id"], target=site["target"], bits=site["bits"],
                          guard=signal(conditions[0]["expr"], 1),
                          data=signal(assignment["right"], len(site["bits"]))))
    return steps


def updates(steps, sampled):
    result = {}
    for step in steps:
        enabled = word(sampled.get(step["guard"]), 1)
        data = word(sampled.get(step["data"]), len(step["bits"]))
        if enabled:
            for i, bit in enumerate(step["bits"]):
                result.setdefault(step["target"], {})[bit] = (data >> i & 1, step["site"])
    return result
