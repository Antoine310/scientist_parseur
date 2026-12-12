"""Exact binary RHS bit origins for bounded packed casts and compositions."""

from collections import Counter

from .addition_candidates import endpoint as selection_endpoint, result_shape
from .arithmetic_range_candidates import package_bounds
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .integral_conversion_chains import apply, literal_bits, shape
from .non_selection_package_candidates import package_value
from .parameter_mux_candidates import inventory
from .selection_composition_candidates import kind, runtime
from .symbols import SignalResolver
from .typed_layout import raw_layouts

SIGN_CAST = {"$signed": True, "$unsigned": False}
MAX_DEPTH = 10
MAX_COORDINATES = 32768
ZERO = {"kind": "local_zero"}


def packed_shape(node):
    if kind(node) in ("ElementSelect", "RangeSelect"):
        state, size = result_shape(node)
        return size - 1, 0, False, state != "bit"
    if kind(node) == "UnaryOp":
        try:
            return shape(node)
        except Unsupported:
            state, size = result_shape(node)
            return size - 1, 0, False, state != "bit"
    return shape(node)


def complement(origins, path):
    result = []
    for origin in origins:
        entry = dict(origin)
        if entry["kind"] == "bit":
            if entry.pop("inverted", False) is False:
                entry["inverted"] = True
        elif entry["kind"] == "local_zero":
            entry = {"kind": "constant_bit", "ast_path": path, "value": 1}
        else:
            entry["value"] ^= 1
        result.append(entry)
    return result


def compose(node, path, resolve, raw, declared, depth=0, package=None, enable_complement=False):
    """Return origins in relative LSB order and the enclosing operation stages."""
    require(depth < MAX_DEPTH, "packed_composition_depth")
    require(isinstance(node, dict), "malformed_packed_rhs")
    typ = packed_shape(node)
    name = node.get("kind")
    n = width(typ)
    if name == "IntegerLiteral":
        values = literal_bits(node.get("value"), typ)
        if "constant" in node:
            require(literal_bits(node["constant"], typ) == values, "packed_literal_constant_disagreement")
        return [{"kind": "constant_bit", "ast_path": path, "value": int(v)} for v in values], []
    if name == "NamedValue" and resolve(node) is None and package is not None:
        fact = package(node)
        values = fact.pop("values_lsb_first")
        return [{"kind": "constant_bit", "ast_path": path, "value": int(v), **fact}
                for v in values], []
    runtime(node)
    if name in ("NamedValue", "ElementSelect", "RangeSelect"):
        if name == "NamedValue":
            source = {**endpoint(node, resolve, raw), "outer_packed_indices": []}
        else:
            source = selection_endpoint(node, resolve, raw, declared)
        require(len(source["bits_lsb_first"]) == n, "packed_composition_leaf_width")
        origins = [{"kind": "bit", "ast_path": path, "signal": source["signal"],
                    "outer_packed_indices": source["outer_packed_indices"], "bit": bit}
                   for bit in source["bits_lsb_first"]]
        return origins, []
    if name == "Concatenation":
        operands = node.get("operands")
        require(isinstance(operands, list) and 1 <= len(operands) <= n and not typ[2],
                "unsupported_packed_concatenation")
        origins, stages = [], []
        for i in reversed(range(len(operands))):
            bits, steps = compose(operands[i], f"{path}/operands/{i}", resolve, raw, declared, depth + 1, package, enable_complement)
            origins.extend(bits)
            stages.extend(steps)
            require(len(origins) <= n, "packed_concatenation_width")
        require(len(origins) == n, "packed_concatenation_width")
        return origins, [*stages, {"ast_path": path, "mode": "concatenate", "result_type": node["type"]}]
    if name == "Replication":
        count, repeated = node.get("count"), node.get("concat")
        require(kind(count) == "IntegerLiteral" and kind(repeated) == "Concatenation"
                and count.get("type") == "int" and isinstance(count.get("value"), str)
                and count["value"].isascii() and count["value"].isdecimal()
                and len(count["value"]) <= 2 and not typ[2], "unsupported_packed_replication")
        repeats = int(count["value"])
        require(1 <= repeats <= n and ("constant" not in count or count["constant"] == count["value"]),
                "packed_replication_count")
        bits, stages = compose(repeated, path + "/concat", resolve, raw, declared, depth + 1, package, enable_complement)
        require(len(bits) * repeats == n, "packed_replication_width")
        return bits * repeats, [*stages, {"ast_path": path, "mode": "replicate",
                                         "count": repeats, "result_type": node["type"]}]
    if name == "Call":
        callee = node.get("subroutine")
        args = node.get("arguments")
        require(isinstance(callee, str) and callee in SIGN_CAST and isinstance(args, list) and len(args) == 1,
                "unsupported_packed_signedness_call")
        argument = args[0]
        require(isinstance(argument, dict), "malformed_packed_signedness_argument")
        source = packed_shape(argument)
        require(width(source) == n and source[3] == typ[3] and typ[2] == SIGN_CAST[callee],
                "packed_signedness_call_type_disagreement")
        origins, stages = compose(argument, path + "/arguments/0", resolve, raw, declared, depth + 1, package, enable_complement)
        return origins, [*stages, {"ast_path": path, "mode": callee, "result_type": node["type"]}]
    if name == "UnaryOp" and enable_complement and node.get("op") == "BitwiseNot":
        operand = node.get("operand")
        require(isinstance(operand, dict), "malformed_packed_complement")
        source = packed_shape(operand)
        require(width(source) == n and source[2:] == typ[2:], "packed_complement_type_disagreement")
        bits, stages = compose(operand, path + "/operand", resolve, raw, declared, depth + 1, package, enable_complement)
        return complement(bits, path), [*stages, {"ast_path": path, "mode": "bitwise_not", "result_type": node["type"]}]
    require(name == "Conversion" and isinstance(node.get("operand"), dict), "unsupported_packed_rhs_node")
    operand = node["operand"]
    origins, stages = compose(operand, path + "/operand", resolve, raw, declared, depth + 1, package, enable_complement)
    mode, positions = apply(origins, packed_shape(operand), typ, ZERO)
    return positions, [*stages, {"ast_path": path, "mode": mode, "result_type": node["type"]}]


def audit_packed_casts(ast, index, rows, *, enable_complement=False):
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    parameters = package_bounds(ast)
    _, local = inventory(ast)

    def package(expr):
        return package_value(expr, parameters, local)

    items = []
    counts = Counter(admitted=0, refused=0, source_coordinates=0, zero_coordinates=0)
    for row in rows:
        path, owner = row["ast_path"], row["instance"]
        assignment = at(ast, path)
        lhs, rhs = assignment["left"], assignment["right"]
        record = dict(row)
        items.append(record)
        try:
            require(row["context"] in ("continuous", "AlwaysComb") and kind(lhs) == "NamedValue"
                    and kind(assignment) == "Assignment" and assignment.get("isNonBlocking") is False
                    and assignment.get("op") is None and assignment.get("timingControl") is None
                    and assignment.get("type") == lhs.get("type") == rhs.get("type"),
                    "unsupported_packed_cast_assignment")
            def resolve(expr):
                return resolver.resolve_exact(owner, expr)

            target = endpoint(lhs, resolve, raw)
            origins, stages = compose(rhs, path + "/right", resolve, raw, declared, package=package,
                                     enable_complement=enable_complement)
            positions = [{"target_bit": dst, "origin": dict(src)}
                         for dst, src in zip(target["bits_lsb_first"], origins, strict=True)]
        except Unsupported as exc:
            record["reason"] = str(exc)
            counts["refused"] += 1
            continue
        record["candidate"] = {"target": target, "positions_lsb_first": positions, "stages": stages,
                               "observation": "rhs_value_at_assignment_evaluation"}
        counts["admitted"] += 1
        counts["zero_coordinates"] += sum(src["kind"] == "local_zero" for src in origins)
        counts["source_coordinates"] += sum(src["kind"] == "bit" for src in origins)
        constants = sum(src["kind"] == "constant_bit" for src in origins)
        if constants:
            counts["constant_coordinates"] += constants
        require(sum(counts[k] for k in ("source_coordinates", "zero_coordinates", "constant_coordinates"))
                <= MAX_COORDINATES, "packed_cast_coordinate_budget")
    return {"schema_version": 1, "scope": "local_binary_packed_rhs_bit_origins",
            "model_domain": "defined_binary_inputs_only", "items": items, "counts": dict(counts, sites=len(items)),
            "historical_graph_promoted": False, "functional_influence": "not_proven"}
