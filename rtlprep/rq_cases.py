"""Rebind repeated case guards by the exact descendant assignment path."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .instance_identity import instance_catalog
from .rq_control import descendants, projected
from .rq_expressions import compare_tree
from .symbols import SignalResolver


def arm_for(node, relative):
    parts = relative.split("/")
    if parts[0] == "defaultCase" and "defaultCase" in node:
        return "default", []
    if len(parts) >= 3 and parts[0] == "items" and parts[2] == "stmt" and parts[1].isdecimal():
        index = int(parts[1])
        if str(index) == parts[1] and index < len(node["items"]):
            return index, node["items"][index]["expressions"]
    raise ValueError("unbound case arm")


def compare_arm(node, relative, guard, resolve):
    arm, labels = arm_for(node, relative)
    expected = "default" if arm == "default" else "item"
    if (guard.get("kind") != "case" or guard.get("branch") != expected
            or guard.get("comparison") != node["condition"]
            or not isinstance(guard.get("labels"), list) or len(guard["labels"]) != len(labels)):
        raise ValueError("case metadata mismatch")

    def compare(expr, output):
        status = compare_tree(expr, output, resolve, lambda *_: None)
        if status == "mismatch" or output.get("kind") == "unsupported":
            raise ValueError("case projection mismatch")
        if expr["kind"] == "NamedValue" and not resolve(expr) and output["kind"] != "constant_reference":
            raise ValueError("unbound label")
        return status

    return dict(arm=arm, selector=compare(node["expr"], guard.get("selector")),
                labels=[compare(src, dst) for src, dst in zip(labels, guard["labels"], strict=True)])


def case_report(ast, report, index, graph, prior):
    rows = snapshot(report)
    inventory = prior["inventory"]
    items = inventory["items"]
    if (prior["stage"] != 362 or prior["configuration"] != report["configuration_id"]
            or digest(sorted(items)) != inventory["ids_sha256"]
            or digest(sorted(k for k, v in items.items() if v["link"] == "none")) != inventory["no_link_sha256"]):
        raise ValueError("different inventory")
    groups = descendants(rows)
    owners, resolver = instance_catalog(ast), SignalResolver(ast, index)
    cases = {}
    for key, item in items.items():
        row = rows[key]
        path = row["ast_path"]
        if item["path"] != path or item["family"] != row["family"] or row["representation"] != "unassessed":
            raise ValueError("inventory site mismatch")
        if row["family"] != "case":
            continue
        node = at(ast, path)
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]
        links = {}
        for assignment, slot in groups[key]:
            site = rows[assignment]
            view = projected(graph, site)
            if not view or not 0 <= slot < len(view["guards"]):
                links[assignment] = dict(refusal="missing_guard")
                continue
            relative = site["ast_path"][len(path)+1:]
            check = compare_arm(node, relative, view["guards"][slot],
                                lambda expr: resolver.resolve_exact(owner, expr))
            links[assignment] = dict(slot=slot, **check)
        cases[key] = dict(path=path, line=node["source_line_start"], comparison=node["condition"],
                          qualifier=node["check"], default="defaultCase" in node,
                          labels=[len(x["expressions"]) for x in node["items"]], links=links)
    return dict(configuration=report["configuration_id"], ast=report["ast_sha256"],
                prior_sha256=digest(prior), cases=cases)
