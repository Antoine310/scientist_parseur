"""Optional occurrence-level structure, independent of historical graph edges."""
from collections import Counter

from .active_hierarchy import hierarchy
from .array_identities import direct_arrays
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at
from .composed_packed_casts import compose
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .integral_conversion_chains import literal_bits, shape
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def binding(connection, path, context, resolve, raw, declared, lexical=None):
    instance, parent, ports, addresses, uses, objects = context
    port = connection.get("port")
    require(isinstance(port, dict) and port.get("kind") == "Port", "missing_port")
    name, addr, direction = port.get("name"), port.get("addr"), port.get("direction")
    require(isinstance(name, str) and name and type(addr) is int and addr > 0
            and addresses.get(addr) == uses.get(addr) == 1 and ports.get(name) == port,
            "ambiguous_or_mismatched_declaration")
    require(direction in ("In", "Out"), "unsupported_port_direction")
    formal = shape(port)
    result = {"instance": instance, "parent": parent, "port": name, "direction": direction,
              "formal_type": port["type"], "declaration_id": objects[id(ports[name])],
              "formal_bits_lsb_first": list(range(formal[1], formal[0] + 1))}
    require(set(connection) <= {"port", "expr"}, "unsupported_connection_metadata")
    if "expr" not in connection:
        return {**result, "binding": "no_serialized_expression"}
    expr = connection["expr"]
    path += "/expr"
    require(isinstance(expr, dict), "malformed_connection")
    if direction == "Out":
        rhs, lhs = expr.get("right"), expr.get("left")
        require(expr.get("kind") == "Assignment" and expr.get("isNonBlocking") is False
                and "op" not in expr and "timingControl" not in expr
                and isinstance(rhs, dict) and rhs.get("kind") == "EmptyArgument"
                and isinstance(lhs, dict) and lhs.get("kind") in ("NamedValue", "ElementSelect", "RangeSelect")
                and expr.get("type") == lhs.get("type") == rhs.get("type"),
                "unsupported_output_adapter")
        expr, path = lhs, path + "/left"
    require(expr.get("kind") in ("NamedValue", "ElementSelect", "RangeSelect", "IntegerLiteral")
            or (expr.get("kind") == "Conversion" and isinstance(expr.get("operand"), dict)
                and expr["operand"].get("kind") == "IntegerLiteral"), "unsupported_port_expression")
    require(shape(expr)[2:] == formal[2:], "port_type_disagreement")
    def lookup(node):
        return resolve(parent, node)

    selector = expr.get("selector")
    if (expr["kind"] == "ElementSelect" and isinstance(selector, dict)
            and selector.get("kind") == "NamedValue" and selector.get("type") == "integer"):
        token = selector.get("symbol")
        source = (lexical or {}).get(token) if isinstance(token, str) else None
        require(source and source["index"] >= 0 and selector.get("constant") == str(source["index"]),
                "unverified_iteration_selector")
        result["selector"] = {"ast_path": path + "/selector", "parameter_id": source["parameter_id"],
                              "index": source["index"]}
        # Reuse the fixed-position validator only after exact lexical resolution.
        expr = {**expr, "selector": {"kind": "IntegerLiteral", "type": "int",
                                     "value": str(source["index"])}}
    if expr["kind"] == "Conversion":
        operand = expr["operand"]
        require(width(shape(operand)) == width(formal)
                and shape(operand)[2] == formal[2], "literal_resize_out_of_scope")
        bits, stages = compose(operand, path + "/operand", lookup, raw, declared)
        require(literal_bits(expr.get("constant"), shape(expr)) == [str(b["value"]) for b in bits],
                "literal_conversion_disagreement")
        stages.append({"ast_path": path, "mode": "binary_position_preserving"})
    else:
        bits, stages = compose(expr, path, lookup, raw, declared)
    require(len(bits) == width(formal), "port_width_disagreement")
    return {**result, "binding": "binary_coordinates", "actual_lsb_first": bits, "stages": stages}


def connections(ast, objects, rows, index, catalog, selectors):
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    contexts = {}
    for row in rows:
        if row["outside_reason"] or row["family"] != "connection":
            continue
        owner = row["instance_ast_path"]
        if owner not in contexts:
            node = at(ast, owner)
            name, parent, _ = catalog.get(id(node), (None, None, None))
            ports, addresses, uses = {}, Counter(), Counter()
            for item in node.get("body", {}).get("members", []):
                if item.get("kind") == "Port" and isinstance(item.get("name"), str):
                    key = item["name"]
                    ports[key] = None if key in ports else item
                    if type(item.get("addr")) is int:
                        addresses[item["addr"]] += 1
            for item in node["connections"]:
                port = item.get("port") if isinstance(item, dict) else None
                if isinstance(port, dict) and type(port.get("addr")) is int:
                    uses[port["addr"]] += 1
            contexts[owner] = name, parent, ports, addresses, uses, objects
        path = row["ast_path"]
        try:
            require(contexts[owner][1] and path.rsplit("/", 1)[0] == owner + "/connections",
                    "unresolved_instance_parent")
            fact = binding(at(ast, path), path, contexts[owner], resolver.resolve_exact, raw, declared,
                           selectors.get(id(at(ast, owner))))
        except Unsupported as exc:
            yield row, None, str(exc)
        else:
            yield row, fact, "elaborated_port_binding"


def supplement(ast, objects, rows, families, views, errors):
    facts = views["structure"] = {}

    def record(row, fact, reason):
        if fact is None:
            row["structure_refusal"] = reason
            return
        key = row["id"]
        if key in facts or row["outside_reason"]:
            raise ValueError("duplicate or excluded structure receipt")
        facts[key] = fact
        counts = families[row["family"]]["representation"]
        counts[row["representation"]] -= 1
        counts["represented"] += 1
        row.update(representation="represented", reason=reason)
        row["locators"].append({"view": "structure", "pointer": "/" + key})

    if "instance_array" in families:
        for disposition in direct_arrays(ast, objects, rows):
            record(*disposition)
    if "index" not in views:
        from .local_index import local_index
        try:
            index = local_index(ast, objects, facts)
        except ValueError as exc:
            errors["local_index"] = str(exc)
            return
        views["local_index"] = index
        for row in rows:
            pointer = index["occurrence_pointers"].get(row["id"])
            if pointer is None:
                continue
            at(index, pointer)
            if row["outside_reason"]:
                raise ValueError("excluded local index occurrence")
            if row["representation"] != "represented":
                counts = families[row["family"]]["representation"]
                counts[row["representation"]] -= 1
                counts["represented"] += 1
                row.update(representation="represented", reason="local_index")
            row["locators"].append({"view": "local_index", "pointer": pointer})
    if "index" in views:
        catalog = instance_catalog(ast)
        scopes, selectors = hierarchy(ast, catalog, objects)
        for row in rows:
            if row["outside_reason"] or row["family"] not in ("generate_scope", "generate_loop", "generate_iteration"):
                continue
            fact = scopes.get(row["id"])
            record(row, fact, "active_generate_path" if fact else "unresolved_generate_identity")
        for disposition in connections(ast, objects, rows, views["index"], catalog, selectors):
            record(*disposition)
