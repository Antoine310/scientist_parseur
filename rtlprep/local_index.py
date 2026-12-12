"""Conservative sub-index. Never feed an incomplete hierarchy to graph producers."""
from collections import Counter

from .index import build_index
from .instance_identity import LOOP_NAME


def local_index(ast, objects, facts):
    """Project direct siblings without changing the AST or its occurrence keys."""
    top, = [m for m in ast["design"]["members"] if m.get("kind") == "Instance"]
    body = top.get("body")
    if not isinstance(body, dict) or not isinstance(body.get("members"), list):
        raise ValueError("unavailable_local_root")
    members = body["members"]
    names = Counter(m.get("name") for m in members if isinstance(m.get("name"), str))
    projected, originals, excluded = [], {}, {}

    def copy_instance(node, **patch):
        copy = {**node, **patch}
        originals[id(copy)] = id(node)
        return copy

    for node in members:
        kind = node.get("kind")
        if node.get("isUninstantiated") is True:
            continue
        if kind == "InstanceArray":
            key = objects[id(node)]
            if key not in facts:
                excluded[key] = "unresolved_array"
                continue
            for child in node["members"]:
                receipt = facts[objects[id(child)]]
                if receipt["array_id"] != key:
                    raise ValueError("array_parent_mismatch")
                name = f"{node['name']}[{receipt['index']}]"
                if receipt["path"] != top["name"] + "." + name:
                    raise ValueError("array_path_mismatch")
                projected.append(copy_instance(child, name=name))
        elif kind == "Instance":
            name = node.get("name")
            if (not isinstance(name, str) or not LOOP_NAME.fullmatch(name) or names[name] != 1
                    or not isinstance(node.get("body"), dict)
                    or not isinstance(node["body"].get("members"), list)):
                excluded[objects[id(node)]] = "unresolved_direct_instance"
                continue
            projected.append(node)
        elif kind in ("Variable", "Port", "Net"):
            projected.append(node)
        elif kind in ("GenerateBlock", "GenerateBlockArray"):
            excluded[objects[id(node)]] = "outside_direct_projection"
    root = copy_instance(top, body={**body, "members": projected})
    tree = {**ast, "design": {**ast["design"], "members": [root]}}
    trace = {}
    index = build_index(tree, expected_top=top["name"], occurrence_trace=trace)
    links = {}
    for identity, (_, _, pointers) in trace.items():
        key = objects[originals.get(identity, identity)]
        pointer, = pointers
        if key in links:
            raise ValueError("duplicate_local_identity")
        links[key] = pointer
    index.update(scope="direct_projection_only", excluded=excluded, occurrence_pointers=links)
    return index
