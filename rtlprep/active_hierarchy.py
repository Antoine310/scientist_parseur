"""Path receipts for active named generate scopes, including leaf scopes."""
from collections import Counter

from .instance_identity import LOOP_NAME, generate_iteration_labels


def hierarchy(ast, catalog, objects):
    scopes, selectors = {}, {}

    def visit(members, prefix, owner, lexical):
        nodes = [m for m in members if isinstance(m, dict) and m.get("isUninstantiated") is not True]
        names = Counter(m["name"] for m in nodes if isinstance(m.get("name"), str))
        for node in nodes:
            kind, name = node.get("kind"), node.get("name")
            if kind == "Instance":
                if id(node) not in catalog:
                    continue
                path = catalog[id(node)][0]
                selectors[id(node)] = lexical
                visit(node["body"].get("members", []), path, path, {})
                continue
            if (kind not in ("GenerateBlock", "GenerateBlockArray") or owner is None
                    or not isinstance(name, str) or not LOOP_NAME.fullmatch(name) or names[name] != 1
                    or not isinstance(node.get("members"), list)):
                continue
            key = objects[id(node)]
            path = prefix + "." + name
            if kind == "GenerateBlock":
                if node.get("isUninstantiated") is not False or node.get("branchKind") == "LoopIteration":
                    continue
                scopes[key] = {"path": path, "owner": owner, "branch": node.get("branchKind")}
                visit(node["members"], path, owner, lexical)
                continue
            labels = generate_iteration_labels(node)
            if labels is None:
                continue
            variable = node["loopVariable"].split()[1]
            scopes[key] = {"path": path, "owner": owner, "active_iterations": len(labels)}
            for block in node["members"]:
                if id(block) not in labels:
                    continue
                param, = [p for p in block["members"] if p.get("kind") == "Parameter" and p["name"] == variable]
                label = prefix + "." + labels[id(block)]
                receipt = {"path": label, "owner": owner, "loop_id": key,
                           "parameter_id": objects[id(param)], "index": int(param["value"])}
                scopes[objects[id(block)]] = receipt
                env = lexical.copy()
                if type(param.get("addr")) is int and param["addr"] > 0:
                    token = f"{param['addr']} {variable}"
                    env[token] = None if token in env else receipt
                visit(block["members"], label, owner, env)

    visit(ast["design"]["members"], "", None, {})
    return scopes, selectors
