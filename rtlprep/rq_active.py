"""Conservative structural scope, relative to the serialized Slang reference."""
from collections import Counter, defaultdict, deque

from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .rq_exclusions import FIELDS, classify, package_members, references
from .rq_links import addresses


def closure(ast, top):
    roots = [f"/design/members/{i}" for i, node in enumerate(ast["design"]["members"])
             if node["kind"] == "Instance"]
    if len(roots) != 1 or at(ast, roots[0])["name"] != top or at(ast, roots[0]).get("isUninstantiated"):
        raise ValueError("expected exactly one elaborated configured top")
    root = roots[0]
    locations = addresses(ast)
    targets, owners = {}, {}

    def add(path, package, node, owner):
        address = str(node.get("addr"))
        if locations.get(address) == [path]:
            targets[address] = path, package, node
            owners[path] = owner

    for path, package, member in package_members(ast):
        add(path, package, member, path)
        if member["kind"] == "EnumType":
            for i, value in enumerate(member["members"]):
                if value["kind"] == "EnumValue":
                    add(f"{path}/members/{i}", package, value, path)

    fields = dict(FIELDS, symbol=FIELDS["symbol"] | {"EnumValue"})
    distance, edges, queue = {root: 0}, [], deque([root])
    while queue:
        origin = queue.popleft()
        for edge in references(at(ast, origin), origin, targets, fields=fields):
            owner = owners[edge["target"]]
            edges.append(dict(origin=origin, owner=owner, **edge))
            if owner not in distance:
                distance[owner] = distance[origin] + 1
                queue.append(owner)
    return root, distance, edges


def scope(ast, report):
    rows = snapshot(report)
    root, distance, edges = closure(ast, report["configuration"]["top"])
    outside = classify(ast, report)["items"]
    items, families = {}, defaultdict(Counter)
    for key, row in rows.items():
        path = row["ast_path"]
        if key not in outside:
            if (path != root and not path.startswith(root + "/")) or at(ast, path).get("kind") != row["ast_kind"]:
                raise ValueError("reference outside configured top")
            group, owner = "instance_tree", root
        else:
            evidence = outside[key]
            owner = evidence.get("owner")
            group = evidence["role"]
            if group == "package":
                if owner not in distance:
                    group = "unresolved"
                else:
                    group = "declaration" if owner == path else "lexical_context"
            elif group == "unknown":
                group = "unresolved"
        items[key] = dict(group=group, owner=owner)
        families[row["family"]][group] += 1
    selected = sorted(k for k, v in items.items() if v["group"] != "unresolved")
    return dict(schema_version=1, scope="explicit_structural_context", root=root,
                configuration_id=report["configuration_id"], ast_sha256=report["ast_sha256"],
                reference_population_sha256=report["reference_population_sha256"],
                distance=distance, edges=edges, items=items, families=dict(families),
                counts=dict(Counter(v["group"] for v in items.values())),
                selected_ids_sha256=digest(selected))


def from_folder(folder):
    """Read a local completeness run, checking its binding to the elaboration."""
    from .analysis_budgets import DEFAULT_BUDGET, inspect_ast
    from .census_query import _load
    from .completeness_delta import MAX_REPORT_BYTES
    from .completeness_reference import inventory

    report, _ = _load(folder / "completeness.json", MAX_REPORT_BYTES)
    ast, sha = _load(folder / "elaborated_ast.json", DEFAULT_BUDGET.max_ast_bytes)
    if sha != report.get("ast_sha256"):
        raise ValueError("unmatched elaboration digest")
    inspect_ast(ast, DEFAULT_BUDGET)
    rows = snapshot(report)
    reference, _, _, opaque = inventory(ast, report["configuration"]["top"],
                                        report["configuration_id"], lambda path: path)
    # File names can be checkout-relative in the report. Compare structural fields.
    if opaque or len(reference) != len(rows) or any(
        item["id"] not in rows or any(rows[item["id"]][k] != v for k, v in item.items() if k != "source")
        for item in reference
    ):
        raise ValueError("structural population differs from elaboration")
    return scope(ast, report)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(from_folder(parser.parse_args().folder), sort_keys=True))
