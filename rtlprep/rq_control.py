"""Cross-check repeated procedural metadata by lexical ancestors."""
from collections import defaultdict

from .capture_omissions import at
from .completeness_delta import snapshot
from .instance_identity import instance_catalog
from .rq_expressions import compare_tree
from .symbols import SignalResolver


def descendants(rows):
    paths = {r["ast_path"]: k for k, r in rows.items()
             if r["family"] in ("conditional", "case", "process") and not r["outside_reason"]}
    groups = defaultdict(list)
    for k, row in rows.items():
        if row["outside_reason"] or row["family"] != "assignment":
            continue
        path = row["ast_path"]
        parents = []
        while path:
            path = path.rpartition("/")[0]
            if path in paths:
                parents.append(paths[path])
        for depth, parent in enumerate(reversed(parents)):
            # An enclosing process occupies no slot in the delivered guard list.
            offset = int(rows[parents[-1]]["family"] == "process")
            groups[parent].append((k, depth-offset))
    return groups


def projected(graph, row):
    if row["representation"] != "represented" or len(row["locators"]) != 1:
        return None
    loc, = row["locators"]
    if loc["view"] != "graph" or not loc["pointer"].startswith("/expressions/items/"):
        return None
    return at(graph, loc["pointer"])


def combined(states):
    if not states:
        return "unchecked"
    return "mismatch" if "mismatch" in states else "partial" if "partial" in states else "match"


def conditionals(ast, report, index, graph, result):
    rows = snapshot(report)
    resolver, owners = SignalResolver(ast, index), instance_catalog(ast)
    for key, writes in descendants(rows).items():
        if key not in result["items"] or rows[key]["family"] != "conditional":
            continue
        r = rows[key]
        owner = owners[id(at(ast, r["instance_ast_path"]))][0]
        stmt = at(ast, r["ast_path"])
        tests = stmt.get("conditions", [])
        if len(tests) != 1 or set(tests[0]) != {"expr"} or stmt.get("check") != "None":
            continue
        evidence = []
        for k, slot in writes:
            obj = projected(graph, rows[k])
            branch = rows[k]["ast_path"][len(r["ast_path"])+1:].split("/")[0]
            expected = {"ifTrue": "then", "ifFalse": "else"}.get(branch)
            status = "partial"
            if obj and expected and 0 <= slot < len(obj.get("guards", [])):
                guard = obj["guards"][slot]
                if guard.get("kind") == "if" and guard.get("branch") == expected:
                    status = compare_tree(tests[0]["expr"], guard.get("expression"),
                                          lambda x: resolver.resolve_exact(owner, x), lambda *_: None)
                elif guard.get("kind") != "unsupported_guard":
                    status = "mismatch"
            evidence.append(dict(assignment=k, slot=slot, branch=expected, status=status))
        result["items"][key].update(status=combined([x["status"] for x in evidence]), evidence=evidence)
