"""Ordered syntax comparison against captured RHS trees, without evaluating them."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .instance_identity import instance_catalog
from .symbols import SignalResolver

SHAPES = {
    "BinaryOp": ("binary", ("left", "right")),
    "UnaryOp": ("unary", ("operand",)),
    "ElementSelect": ("element_select", ("value", "selector")),
    "RangeSelect": ("range_select", ("value", "left", "right")),
    "Concatenation": ("concatenation", ("operands",)),
    "Replication": ("replication", ("count", "concat")),
    "Conversion": ("conversion", ("operand",)),
    "ConditionalOp": ("conditional", ("conditions", "left", "right")),
}


def compare_tree(node, view, resolve, record, path="", depth=0):
    """Match operators and ordered leaves. Type conversions lack delivered types."""
    if depth > 64 or not isinstance(node, dict):
        return "partial"
    kind = node["kind"]
    if not isinstance(view, dict):
        return "mismatch"
    output = view.get("kind")
    if output == "unsupported":
        return "partial"
    if kind == "NamedValue":
        name = node["symbol"].split(" ", 1)[-1]
        if view.get("name") != name:
            return "mismatch"
        signal = resolve(node)
        if signal is None:
            return "partial"
        return "match" if output == "signal" and view.get("path") == signal else "mismatch"
    if kind.endswith("Literal"):
        return "match" if (output, view.get("literal_kind"), view.get("value")) == (
            "literal", kind, node.get("value")) else "mismatch"
    if kind not in SHAPES:
        return "partial"
    tag, fields = SHAPES[kind]
    states = []
    if output != tag or (kind in ("BinaryOp", "UnaryOp") and node["op"] != view.get("operator")):
        states.append("mismatch")
    elif kind == "Conversion" and view.get("ast_kind") != kind:
        states.append("mismatch")
    else:
        if kind in ("Conversion", "RangeSelect"):
            states.append("partial")  # missing type information or selection mode
        for field in fields:
            child, projected = node[field], view.get(field)
            pointer = path + "/" + field
            if isinstance(child, list):
                if not isinstance(projected, list) or len(child) != len(projected):
                    states.append("mismatch")
                    continue
                for i, (src, dst) in enumerate(zip(child, projected)):
                    if field == "conditions":
                        if set(src) != {"expr"}:
                            states.append("partial")
                            continue
                        src = src["expr"]
                    states.append(compare_tree(src, dst, resolve, record, f"{pointer}/{i}", depth+1))
            else:
                states.append(compare_tree(child, projected, resolve, record, pointer, depth+1))
    status = "mismatch" if "mismatch" in states else "partial" if "partial" in states else "match"
    record(node, path, status)
    return status


def rhs(ast, report, index, graph, result, *, conditions=False):
    """Only direct represented assignment roots with an exact target binding."""
    rows = snapshot(report)
    resolver = SignalResolver(ast, index)
    owners = instance_catalog(ast)
    selected = {id(at(ast, rows[k]["ast_path"])): item for k, item in result["items"].items()}

    def record(node, path, status):
        item = selected.get(id(node))
        if item is not None and (conditions or node["kind"] not in ("Conversion", "ConditionalOp")):
            item.update(status=status, pointer=path, assignment=key)

    for key, row in rows.items():
        if row["family"] != "assignment" or row["representation"] != "represented":
            continue
        node = at(ast, row["ast_path"])
        loc, = row["locators"]
        if loc["view"] != "graph" or not loc["pointer"].startswith("/expressions/items/"):
            continue
        obj = at(graph, loc["pointer"])
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]
        base = node["left"]
        while base["kind"] in ("ElementSelect", "RangeSelect"):
            base = base["value"]
        target = resolver.resolve_exact(owner, base)
        if (not target or target != obj["target"] or obj["source"]["line"] != node["source_line_start"]
                or obj["source"]["file"] != node["source_file_start"]):
            raise ValueError("unbound expression root")
        compare_tree(node["right"], obj["expression"], lambda x: resolver.resolve_exact(owner, x),
                     record, loc["pointer"] + "/expression")
