"""Structural evidence beside the frozen Slang outside-scope population."""
from collections import Counter, deque

from .capture_omissions import at
from .completeness_delta import snapshot


def package_members(ast):
    for i, unit in enumerate(ast["design"]["members"]):
        for j, package in enumerate(unit.get("members", [])):
            if package.get("kind") == "Package":
                for k, member in enumerate(package.get("members", [])):
                    path = f"/design/members/{i}/members/{j}/members/{k}"
                    yield path, package["name"], member


def role(ast, path, reason, members, active):
    if reason == "outside_configured_instance_tree":
        parent = path
        while parent:
            if parent in members:
                return dict(role="package", owner=parent, package=members[parent])
            parent = parent.rpartition("/")[0]
    elif reason == "serialized_output_port_adapter":
        parent, _, key = path.rpartition("/")
        conn = at(ast, parent)
        expr = conn.get("expr", {})
        if (parent in active and key == "expr" and conn["port"]["direction"] == "Out"
                and expr.get("kind") == "Assignment" and expr["right"]["kind"] == "EmptyArgument"
                and expr["left"]["kind"] == "NamedValue"):
            return dict(role="adapter", owner=parent, port=conn["port"]["name"])
    elif reason == "elaboration_time_generate_control":
        parent = path
        while parent:
            parent, _, key = parent.rpartition("/")
            if key in ("initialExpression", "stopExpression", "iterExpression"):
                array = at(ast, parent)
                if array["kind"] == "GenerateBlockArray":
                    iterations = [f"{parent}/members/{i}" for i, block in enumerate(array["members"])
                                  if block.get("branchKind") == "LoopIteration"
                                  and f"{parent}/members/{i}" in active]
                    if iterations:
                        return dict(role="control", owner=parent, field=key, iterations=iterations)
    return dict(role="unknown")


def classify(ast, report):
    rows = snapshot(report)
    active = {v["ast_path"] for v in rows.values() if not v["outside_reason"]
              and v["family"] in ("generate_iteration", "connection")}
    members = {p: name for p, name, _ in package_members(ast)}
    files = report["configuration"]["opened_files_sha256"]
    items = {}
    for key, row in rows.items():
        reason = row["outside_reason"]
        if not reason:
            continue
        path = row["ast_path"]
        if at(ast, path).get("kind") != row["ast_kind"]:
            raise ValueError("outside AST kind mismatch")
        source = row["source"]
        items[key] = dict(ast_path=path, family=row["family"], outside_reason=reason,
                          representation=row["representation"], source=source,
                          file_sha256=files.get(source["file"]) if source else None,
                          **role(ast, path, reason, members, active))
    return dict(configuration_id=report["configuration_id"], ast_sha256=report["ast_sha256"],
                reference_population_sha256=report["reference_population_sha256"],
                counts=dict(Counter(v["role"] for v in items.values())), items=items)


TYPE_KINDS = {"TypeAlias", "EnumType"}
FIELDS = {"symbol": {"Parameter"}, "subroutine": {"Subroutine"},
          **dict.fromkeys(("type", "returnType", "baseType", "target"), TYPE_KINDS)}


def references(node, path, targets, *, fields=FIELDS):
    """Emit only explicit, uniquely resolved Slang member handles."""
    if isinstance(node, list):
        for i, child in enumerate(node):
            yield from references(child, f"{path}/{i}", targets, fields=fields)
    elif isinstance(node, dict) and not node.get("isUninstantiated") and node.get("kind") != "Package":
        for key in sorted(node):
            child = node[key]
            if key in fields and isinstance(child, str):
                address, _, name = child.partition(" ")
                if address in targets:
                    target, package, decl = targets[address]
                    simple = decl.get("name")
                    if (simple and decl["kind"] in fields[key]
                            and name in (simple, f"{package}::{simple}")):
                        yield dict(path=path, field=key, target=target)
            elif isinstance(child, (list, dict)):
                escaped = key.replace("~", "~0").replace("/", "~1")
                yield from references(child, f"{path}/{escaped}", targets, fields=fields)


def qualify(ast, result, *, indirect=False):
    from .rq_links import addresses

    locations = addresses(ast)
    targets = {str(node["addr"]): (path, package, node)
               for path, package, node in package_members(ast)
               if "addr" in node and locations[str(node["addr"])] == [path]}
    edges = [edge for i, node in enumerate(ast["design"]["members"]) if node["kind"] == "Instance"
             for edge in references(node, f"/design/members/{i}", targets)]
    direct = {edge["target"] for edge in edges}
    if indirect:
        distance = dict.fromkeys(sorted(direct), 1)
        queue = deque(distance)
        context = []
        while queue:
            owner = queue.popleft()
            for edge in references(at(ast, owner), owner, targets):
                context.append(dict(owner=owner, **edge))
                target = edge["target"]
                if target not in distance:
                    distance[target] = distance[owner] + 1
                    queue.append(target)
        result.update(context=context, distance=distance)
    for item in result["items"].values():
        if item["role"] != "package":
            continue
        owner = item["owner"]
        item["relation"] = "unresolved"
        if owner in direct:
            item["relation"] = "direct" if item["ast_path"] == owner else "inside_direct"
        elif indirect and owner in distance:
            item["relation"] = "indirect" if item["ast_path"] == owner else "inside_indirect"
    result["edges"] = edges
    result["relations"] = dict(Counter(v["relation"] for v in result["items"].values()
                                       if v["role"] == "package"))
