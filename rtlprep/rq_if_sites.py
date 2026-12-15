"""Cross-reference #362 sites without adding case descendants to if evidence."""
from collections import Counter

from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .instance_identity import instance_catalog
from .rq_control import descendants, projected
from .rq_controls import guard_slot
from .rq_enrichment import obstacles
from .rq_expressions import compare_tree
from .symbols import SignalResolver


def guard_evidence(ast, graph, rows, group, control, path, resolve, fields):
    prefix = control + "/conditions/0/expr"
    if path != prefix and not path.startswith(prefix+"/"):
        raise ValueError("outside condition")
    root, target = at(ast, prefix), at(ast, path)
    copies = {}
    for key, slot in group:
        row = rows[key]
        branch = row["ast_path"][len(control)+1:].split("/")[0]
        view = projected(graph, row)
        expr = guard_slot(view, slot, branch)
        if expr is None:
            copies[key] = dict(status="missing", slot=slot)
            continue
        base = row["locators"][0]["pointer"]+f"/guards/{slot}/expression"
        found = []

        def capture(node, pointer, status):
            if node is target:
                found.append((pointer, status))

        if compare_tree(root, expr, resolve, capture, base) == "mismatch" or len(found) != 1:
            raise ValueError("guard tree mismatch")
        pointer, status = found[0]
        causes = [p for p, _ in obstacles(target, at(graph, pointer), resolve, path)]
        if (status == "partial") != bool(causes):
            raise ValueError("unexplained guard status")
        copies[key] = dict(slot=slot, pointer=pointer, status=status, branch=branch,
                           fields=causes, unresolved=[p for p in causes if p not in fields or "refusal" in fields[p]])
    return copies


def attach_sites(ast, report, index, graph, prior, result):
    rows = snapshot(report)
    groups = descendants(rows)
    owners, resolver = instance_catalog(ast), SignalResolver(ast, index)
    sites, remaining = {}, []
    for key, item in prior["inventory"]["items"].items():
        if item["link"] != "none":
            continue
        ctx = item["context"]
        if not ctx or ctx["family"] not in ("case", "conditional"):
            remaining.append(key)
            continue
        parent = rows[ctx["id"]]
        path, control = item["path"], parent["ast_path"]
        if parent["family"] != ctx["family"] or not path.startswith(control+"/"):
            raise ValueError("foreign context")
        if item["family"] == "case":
            if key not in result["cases"]:
                raise ValueError("case missing")
            entry = dict(kind="nested_case", case=key)
        elif ctx["family"] == "case":
            case = result["cases"][ctx["id"]]
            suffix = path[len(control)+1:]
            if suffix == "expr" or suffix.startswith("expr/"):
                entry = dict(kind="selector", case=ctx["id"])
            else:
                tokens = suffix.split("/")
                if len(tokens) != 4 or tokens[0] != "items" or tokens[2] != "expressions":
                    raise ValueError("not a direct label")
                arm, label = int(tokens[1]), int(tokens[3])
                value = case["domain"]["groups"][arm][label]
                entry = dict(kind="label", case=ctx["id"], arm=arm, label=label, value=value)
        else:
            owner = owners[id(at(ast, parent["instance_ast_path"]))][0]
            copies = guard_evidence(ast, graph, rows, groups[ctx["id"]], control, path,
                                    lambda n: resolver.resolve_exact(owner, n), prior["fields"])
            if not copies or any(v["status"] == "missing" or v.get("unresolved") for v in copies.values()):
                kind = "incomplete"
                remaining.append(key)
            else:
                kind = "if_partial" if any(v["status"] == "partial" for v in copies.values()) else "if_match"
            entry = dict(kind=kind, copies=copies)
        sites[key] = dict(path=path, parent=ctx["id"], **entry)
    result["sites"] = sites
    result["counts"] = Counter(v["kind"] for v in sites.values())
    roots = set(result["cases"]) - sites.keys()
    if not roots <= set(remaining):
        raise ValueError("case outside previous residual")
    result["root_cases"] = sorted(roots)
    remaining = set(remaining) - roots
    result["remaining"] = sorted(remaining)
    result["remaining_sha256"] = digest(sorted(remaining))
