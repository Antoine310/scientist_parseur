"""Consolidate comparable evidence without assigning a global graph score."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.compare_graph_facts import compare
from scripts.graph_bindings import analyze
from scripts.parent_oracles import oracle


def expression_kind(expr, path):
    """Check only the three continuous assignment forms in this fixture."""
    source = path+".d"
    if expr["kind"] == "binary":
        right = expr["right"]
        require(expr["operator"] == "BinaryXor" and expr["left"]["path"] == source
                and right["kind"] == "conversion"
                and right["operand"] == {"kind": "constant_reference", "name": "FLIP"}, "xor")
        return "xor_flip"
    if expr["kind"] == "unary":
        require(expr["operator"] == "BitwiseNot" and expr["operand"]["path"] == source, "not")
        return "invert"
    require(expr["kind"] == "signal" and expr["path"] == source, "identity")
    return "identity"


def continuous(row, tag):
    types = oracle(tag)["paths"]
    kinds = {"bit_cell": "xor_flip", "bypass": "identity", "marker": "invert"}
    ref = {p: kinds[m] for p, m in types.items() if m in kinds}
    graph = row["rtlprep"]["graph"]
    pairs = [(r["source"], r["target"]) for r in graph["edges"] if r["kind"] == "data"]
    require(sorted(pairs) == sorted((p+".d", p+".q") for p in ref), "data edges")
    actual = {}
    for item in graph["expressions"]["items"]:
        path, signal = item["target"].rsplit(".", 1)
        require(item["assignment_kind"] == "continuous" and signal == "q" and path not in actual,
                "assignment identity")
        actual[path] = expression_kind(item["expression"], path)
    require(actual == ref, "operator drift")

    kg = row["kgraph"]
    nodes = dict(kg["nodes"])
    flows = {}
    for src, dst, _, edge in kg["edges"]:
        node = nodes[src]
        if node["kind"] != "process" or edge["kind"] not in ("reads", "drives"):
            continue
        require(node["attrs"]["style"] == "continuous_assign", "style")
        flows.setdefault(src, []).append((edge["kind"], nodes[dst]["qualified_name"]))
    owners = []
    for src, ends in flows.items():
        name = nodes[src]["qualified_name"].split(".")[0]
        require(sorted(ends) == [("drives", name+".q"), ("reads", name+".d")], "process endpoints")
        owners.append(name)
    require(sorted(owners) == sorted(kinds), "process inventory")
    return dict(rtlprep_operators=actual, kgraph_process_endpoints={k: sorted(v) for k, v in flows.items()},
                scope="local syntax and endpoints only")


def counts(diff):
    return {k: len(v) for k, v in diff.items()}


def matrix(row, tag):
    facts = compare(row, tag)
    bindings = analyze(row, tag)
    for tool, scope in (("rtlprep", "active"), ("kgraph", "syntax")):
        for field in facts["scores"][tool][scope].values():
            require(not field["added"] and not field["missing"], "reference drift")
    for key in ("rtl_with_selections", "kgraph"):
        require(not bindings[key]["added"] and not bindings[key]["missing"], "binding drift")
    graph = row["kgraph"]
    nodes = dict(graph["nodes"])
    macros = [(e["kind"], nodes[src]["file"], nodes[dst]["name"], e["attrs"].get("line"))
              for src, dst, _, e in graph["edges"] if e["kind"] in ("defines_macro", "uses_macro")]
    mid = [s["instance_path"] for s in row["rtlprep"]["index"]["signals"] if s["name"] == "mid"]
    require(sorted(mid) == ["fabric.a", "fabric.b"], "signal scope")
    require([n["qualified_name"] for n in nodes.values() if n["kind"] == "signal"] == ["pair_lane.mid"],
            "signal declaration")
    require(sorted(macros) == [("defines_macro", "macro_lane.sv", "PLACE_UNIT", None),
                               ("uses_macro", "macro_lane.sv", "PLACE_UNIT", 3)], "macro")
    require(bindings["parameter_text"] == [("fabric", "s", "selector", "TAG", "TAG"),
                                           ("pair_lane", "tail", "bit_cell", "FLIP", "1")], "overrides")
    return dict(files=row["files"], common={k: len(v["common"]) for k, v in facts["overlap"].items()},
                scores={tool: {scope: {k: counts(v) for k, v in fields.items()}
                               for scope, fields in scopes.items()} for tool, scopes in facts["scores"].items()},
                bindings={k: counts(bindings[k]) for k in ("rtl_edges", "rtl_with_selections", "kgraph")},
                assignments=continuous(row, tag), macro=sorted(macros), parameter_text=bindings["parameter_text"],
                mid=dict(declaration="pair_lane.mid", instances=sorted(mid)),
                untested=["effective_values", "temporal_behavior", "cdc", "functional_influence", "LLM"])


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())
    require(set(data) == {"0", "1"}, "panel")
    print(json.dumps({tag: matrix(row, int(tag)) for tag, row in data.items()}, sort_keys=True))
