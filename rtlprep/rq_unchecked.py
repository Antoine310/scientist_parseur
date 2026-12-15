"""Partition historical unchecked IDs and link only exact, same-AST evidence."""
from collections import Counter
from .completeness_delta import snapshot
from .completeness_reference import digest
from .rq_population import reconcile

CONTEXTS = {"assignment", "process", "conditional", "case", "procedural_loop", "parameter",
            "generate_loop", "generate_iteration", "generate_scope", "connection", "variable",
            "net", "subroutine", "instance", "type_alias", "genvar"}


def context(path, anchors):
    """Nearest enclosing declaration or statement, excluding the occurrence itself."""
    parent = path.rpartition("/")[0]
    while parent:
        if parent in anchors:
            key, family = anchors[parent]
            field = path[len(parent)+1:].split("/", 1)[0]
            return dict(id=key, family=family, field=field)
        parent = parent.rpartition("/")[0]
    return None


def inventory(report, before, result):
    reconcile(report, before)
    if (result["configuration"] != report["configuration_id"]
            or result["baseline_sha256"] != digest(before["items"])):
        raise ValueError("unbound baseline")
    rows = snapshot(report)
    anchors = {}
    for key, row in rows.items():
        path = row["ast_path"]
        if row["family"] in CONTEXTS and not row["outside_reason"]:
            if path in anchors:
                raise ValueError("ambiguous context")
            anchors[path] = key, row["family"]
    covered = set()
    for key, item in before["items"].items():
        if item["status"] in ("partial", "match"):
            covered.add(key)
        elif item["status"] != "unchecked":
            raise ValueError("invalid historical state")
    ids = {k for k, row in rows.items() if row["representation"] == "unassessed"} - covered
    if ids & result["controls"].keys():
        raise ValueError("overlapping populations")
    evidence = {p: "guard_field" for p, fact in result["fields"].items() if "refusal" not in fact}
    for order in result["orders"].values():
        if "refusal" not in order:
            if order["loop"] in evidence:
                raise ValueError("ambiguous evidence")
            evidence[order["loop"]] = "loop_order"
    items, families = {}, {}
    for key in sorted(ids):
        row = rows[key]
        path, family = row["ast_path"], row["family"]
        link = evidence.pop(path, "none")
        items[key] = dict(family=family, path=path, context=context(path, anchors), link=link)
        families.setdefault(family, Counter())[link] += 1
    if evidence:
        raise ValueError("evidence outside population")
    return dict(items=items, families=families, ids_sha256=digest(sorted(ids)),
                no_link_sha256=digest(sorted(k for k, v in items.items() if v["link"] == "none")))
