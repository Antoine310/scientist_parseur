"""Measure declaration anchors inside already verified wide process windows."""
from collections import defaultdict

from .capture_omissions import at


def references(node, path):
    if isinstance(node, dict):
        if node.get("kind") == "NamedValue":
            yield path, node
        for key, child in node.items():
            yield from references(child, f"{path}/{key}")
    elif isinstance(node, list):
        for i, child in enumerate(node):
            yield from references(child, f"{path}/{i}")


def contexts(ast, rows, index, resolver, owners, windows):
    declarations = defaultdict(list)
    for s in index["signals"]:
        declarations[s.get("path") or s["instance_path"]+"."+s["name"]].append(s["source"])
    out = {}
    for context in windows:
        target = context["target"]
        file = context["declaration"]["file"]
        candidates = []
        for key, row in rows.items():
            if row["family"] != "process":
                continue
            node = at(ast, row["ast_path"])
            if (node["source_file"].endswith("/"+file) and
                    [node["source_line"], node["body"].get("source_line_end")] == context["span"]):
                candidates.append((key, row, node))
        if len(candidates) != 1 or target in out:
            raise ValueError("ambiguous process")
        key, row, node = candidates[0]
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]
        signals, unresolved = {}, []
        for pointer, ref in references(node, row["ast_path"]):
            name = resolver.resolve_exact(owner, ref)
            if not name or len(declarations[name]) != 1:
                unresolved.append(pointer)
                continue
            source, = declarations[name]
            inside = source["file"] == node["source_file"] and any(
                w["file"] == file and w["first"] <= source["line"] <= w["last"]
                for w in context["wide"])
            signals.setdefault(name, dict(source=source, inside=inside, uses=[]))["uses"].append(pointer)
        if target not in signals:
            raise ValueError("unbound target")
        out[target] = dict(process=key, signals=signals, unresolved=unresolved)
    return out


def direct_role(ast, path):
    """Syntactic role for direct references, without inferring data flow."""
    node = at(ast, path)
    if node.get("kind") != "NamedValue":
        return "unknown"
    parent, field = path.rsplit("/", 1)
    obj = at(ast, parent)
    if obj.get("kind") == "Assignment" and not obj.get("op"):
        return {"left": "write", "right": "read"}.get(field, "unknown")
    if obj.get("kind") == "SignalEvent" and field == "expr":
        return "event"
    if obj.get("kind") == "UnaryOp" and field == "operand":
        parent, field = parent.rsplit("/", 1)
    parts = parent.rsplit("/", 2)
    if (field == "expr" and len(parts) == 3 and parts[1] == "conditions" and parts[2].isdecimal()
            and at(ast, parts[0]).get("kind") == "Conditional"):
        return "guard"
    return "unknown"
