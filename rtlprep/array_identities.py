"""One-dimensional direct instance arrays with a complete scalar input split."""
from collections import Counter
import re

from .array_dependencies import Unsupported
from .dynamic_conversion_candidates import require
from .instance_identity import LOOP_NAME, MAX_INSTANCES

BOUNDS = re.compile(r"\[(0|[1-9][0-9]{0,4}):(0|[1-9][0-9]{0,4})\]")


def split_witness(child, size, signals, objects):
    body = child.get("body")
    require(child.get("kind") == "Instance" and child.get("name") == "" and not child.get("isUninstantiated")
            and isinstance(body, dict) and body.get("kind") == "InstanceBody"
            and isinstance(body.get("definition"), str) and body.get("name")
            and isinstance(child.get("connections"), list), "unresolved_array_element")
    inputs = [p for p in body.get("members", []) if p.get("kind") == "Port" and p.get("direction") == "In"]
    require(len(inputs) == 1 and inputs[0].get("type") == "logic", "need_one_scalar_input")
    entries = [c for c in child["connections"] if c.get("port") == inputs[0]]
    require(len(entries) == 1, "ambiguous_input_binding")
    expr = entries[0].get("expr")
    require(isinstance(expr, dict) and expr.get("kind") == "ElementSelect"
            and expr.get("type") == "logic", "missing_scalar_split")
    base, selector = expr.get("value"), expr.get("selector")
    require(isinstance(base, dict) and base.get("kind") == "NamedValue"
            and isinstance(base.get("symbol"), str) and base["symbol"] in signals
            and signals[base["symbol"]] == base.get("type") == f"logic[{size - 1}:0]",
            "unresolved_split_bus")
    require(isinstance(selector, dict) and selector.get("kind") == "IntegerLiteral"
            and selector.get("type") == "int" and set(selector) <= {"kind", "type", "value", "constant"}
            and isinstance(selector.get("value"), str) and re.fullmatch(r"0|[1-9][0-9]{0,4}", selector["value"])
            and selector.get("constant", selector["value"]) == selector["value"], "ambiguous_split_index")
    return (body["definition"], base["symbol"], inputs[0]["name"]), int(selector["value"]), objects[id(entries[0])]


def resolve_array(node, top, names, signals, objects):
    name, raw = node.get("name"), node.get("range")
    require(isinstance(name, str) and LOOP_NAME.fullmatch(name) and names[name] == 1, "ambiguous_array_name")
    require(isinstance(raw, str) and BOUNDS.fullmatch(raw), "unsupported_array_range")
    left, right = map(int, BOUNDS.fullmatch(raw).groups())
    size = abs(left - right) + 1
    children = node.get("members")
    require(2 <= size <= MAX_INSTANCES and isinstance(children, list) and len(children) == size,
            "array_cardinality")
    witnesses = [split_witness(child, size, signals, objects) for child in children]
    require(len({key for key, _, _ in witnesses}) == 1 and {i for _, i, _ in witnesses} == set(range(size)),
            "inconsistent_array_split")
    path = top + "." + name
    key = objects[id(node)]
    facts = {key: {"path": path, "bounds": [left, right], "elements": size}}
    for child, (_, bit, connection) in zip(children, witnesses, strict=True):
        index = right + (bit if left > right else -bit)
        facts[objects[id(child)]] = {"path": f"{path}[{index}]", "module": child["body"]["name"],
                                     "array_id": key, "index": index, "split_bit": bit,
                                     "witness_connection_id": connection}
    return facts


def direct_arrays(ast, objects, rows):
    top, = [m for m in ast["design"]["members"] if m.get("kind") == "Instance"]
    members = top["body"]["members"]
    names = Counter(m["name"] for m in members if isinstance(m.get("name"), str))
    signals, facts, errors = {}, {}, {}
    for member in members:
        if member.get("kind") in ("Variable", "Net") and type(member.get("addr")) is int:
            token = f"{member['addr']} {member['name']}"
            signals[token] = None if token in signals else member.get("type")
    for node in members:
        if node.get("kind") == "InstanceArray" and node.get("isUninstantiated") is not True:
            try:
                facts.update(resolve_array(node, top["name"], names, signals, objects))
            except Unsupported as exc:
                errors[objects[id(node)]] = str(exc)
    for row in rows:
        key = row["id"]
        if not row["outside_reason"] and (key in facts or row["family"] == "instance_array"):
            yield row, facts.get(key), ("array_split_identity" if key in facts
                                       else errors.get(key, "not_direct_top_array"))
