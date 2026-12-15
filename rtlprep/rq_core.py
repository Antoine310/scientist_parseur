"""Field-level checks independent of the structural binding producer."""
from collections import Counter
import re

from .capture_omissions import at
from .completeness_delta import snapshot


def direct_binding(ast, row, by_path):
    """Narrow oracle for flat child ports wired to simple parent declarations."""
    instance = row["instance_ast_path"]
    parent, sep, index = instance.rpartition("/body/members/")
    if not sep or not index.isdigit() or at(ast, parent)["kind"] != "Instance":
        return None
    path = row["ast_path"]
    conn = at(ast, path)
    port = conn["port"]
    expr = conn.get("expr", {})
    pointer = path + "/expr"
    if port["direction"] == "Out":
        if (expr.get("kind") != "Assignment" or expr.get("right", {}).get("kind") != "EmptyArgument"
                or expr.get("isNonBlocking") is not False or "op" in expr or "timingControl" in expr):
            return None
        expr = expr["left"]
        pointer += "/left"
    elif port["direction"] != "In":
        return None
    match = re.fullmatch(r"logic(?:\[([0-9]+):0\])?", port["type"])
    if not match or expr.get("kind") != "NamedValue" or expr["type"] != port["type"]:
        return None
    high = int(match[1] or 0)
    if high >= 65536:
        return None
    address, _, name = expr["symbol"].partition(" ")
    candidates = [m for m in at(ast, parent)["body"]["members"] if str(m.get("addr")) == address]
    if len(candidates) != 1 or candidates[0]["kind"] not in ("Variable", "Net"):
        return None
    decl = candidates[0]
    if decl["name"] != name or decl["type"] != port["type"]:
        return None
    slots = [i for i, m in enumerate(at(ast, instance)["body"]["members"]) if m == port]
    if len(slots) != 1:
        return None
    formal = by_path[f"{instance}/body/members/{slots[0]}"]
    ancestors = []
    current = parent
    while current:
        node = at(ast, current)
        if node["kind"] != "Instance":
            return None
        ancestors.append(node["name"])
        if "/body/members/" not in current:
            break
        current, _, slot = current.rpartition("/body/members/")
        if not slot.isdigit():
            return None
    prefix = ".".join(reversed(ancestors))
    bits = list(range(high + 1))
    return dict(instance=prefix + "." + at(ast, instance)["name"], parent=prefix,
                port=port["name"], direction=port["direction"], formal_type=port["type"],
                declaration_id=formal["id"], formal_bits_lsb_first=bits, binding="binary_coordinates", stages=[],
                actual_lsb_first=[dict(kind="bit", ast_path=pointer, signal=prefix + "." + name,
                                       outer_packed_indices=[], bit=i) for i in bits])


def omitted_literal(node):
    """Record only blocking assignments of known converted binary constants."""
    if (node.get("kind") != "Assignment" or node.get("isNonBlocking") is not False
            or "op" in node or "timingControl" in node):
        return None
    lhs, rhs = node["left"], node["right"]
    index = None
    if lhs["kind"] == "ElementSelect":
        value = lhs["selector"].get("constant", "")
        if not value.isdecimal():
            return None
        index = int(value)
        lhs = lhs["value"]
    if lhs["kind"] != "NamedValue" or rhs["kind"] != "Conversion":
        return None
    match = re.fullmatch(r"([0-9]+)'b([01]+)", rhs.get("constant", ""))
    if not match or len(match[2]) > int(match[1]):
        return None
    return dict(target=lhs["symbol"].split(" ", 1)[1], index=index,
                width=int(match[1]), value=int(match[2], 2))


def compare(ast, report, structure, scope):
    rows = snapshot(report)
    if (set(rows) != set(scope["items"]) or any(scope[k] != report[k] for k in
            ("ast_sha256", "configuration_id", "reference_population_sha256"))):
        raise ValueError("unmatched scope")
    by_path = {r["ast_path"]: r for r in rows.values()}
    counts, bindings, literals = Counter(), {}, {}
    for key, row in rows.items():
        group = scope["items"][key]["group"]
        counts[group, row["family"], row["representation"]] += 1
        if row["family"] == "connection" and not row["outside_reason"]:
            expected = direct_binding(ast, row, by_path)
            if expected is not None:
                if structure.get(key) != expected or {"view": "structure", "pointer": "/" + key} not in row["locators"]:
                    raise ValueError(f"direct binding mismatch {key}")
                bindings[key] = len(expected["actual_lsb_first"])
        if row["family"] == "assignment" and row["representation"] == "omitted":
            fact = omitted_literal(at(ast, row["ast_path"]))
            if fact:
                literals[key] = fact
    return dict(cells=[dict(group=g, family=f, representation=s, count=n)
                       for (g, f, s), n in sorted(counts.items())],
                checked_binding_widths=bindings, omitted_literals=literals)
