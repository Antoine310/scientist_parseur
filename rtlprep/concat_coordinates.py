"""Bind PR109 flat targets to v1 sites with a direct, equal-width named RHS."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .concat_nba_targets import Refusal, require
from .instance_identity import instance_catalog
from .slice_writers import inventory
from .symbols import SignalResolver
from .typed_layout import raw_layouts
from .vector_concat_nba import coordinates, flatten


def analyze(ast, report, index):
    rows = snapshot(report)
    pop = inventory(ast, report, index)
    resolver = SignalResolver(ast, index)
    declared = raw_layouts(index)
    variables = {s.get("path") or s["instance_path"]+"."+s["name"]
                 for s in index["signals"] if s.get("kind") == "Variable"}
    catalog = instance_catalog(ast)
    for site in pop["items"]:
        row = rows[site["id"]]
        node = at(ast, row["ast_path"])
        if node["left"]["kind"] != "Concatenation":
            continue
        owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
        args = (lambda x: resolver.resolve_exact(owner, x), declared, variables, declared)
        try:
            require(site["process"] and not node.get("op") and not node.get("timingControl"), "not_plain_nba")
            targets = flatten(node["left"], *args, target=True)
            require(len(targets) == len(set(targets)), "overlapping_target_coordinates")
            require(node["right"]["kind"] == "NamedValue" and node["type"] == node["left"]["type"],
                    "not_direct_copy")
            sources = coordinates(node["right"], *args, target=False)
            require(len(sources) == len(targets), "width_mismatch")
            site["copy_lsb_first"] = [dict(target=t, bit=b, signal=s, source_bit=i)
                                      for (t, b), (s, i) in zip(targets, sources)]
        except Refusal as exc:
            site["copy_refusal"] = str(exc)
    return dict(pop, configuration_id=report["configuration_id"])
