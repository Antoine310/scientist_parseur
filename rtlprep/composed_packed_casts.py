"""Exact binary RHS bit origins for bounded packed casts and compositions."""

from collections import Counter

from .addition_candidates import endpoint as selection_endpoint, result_shape
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .integral_conversion_chains import apply, shape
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
    return shape(node)


def compose(node, path, resolve, raw, declared, depth=0):
    """Return origins in relative LSB order and the enclosing operation stages."""
    require(depth < MAX_DEPTH, "packed_composition_depth")
    runtime(node)
    typ = packed_shape(node)
    name = node["kind"]
    n = width(typ)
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
            bits, steps = compose(operands[i], f"{path}/operands/{i}", resolve, raw, declared, depth + 1)
            origins.extend(bits)
            stages.extend(steps)
            require(len(origins) <= n, "packed_concatenation_width")
        require(len(origins) == n, "packed_concatenation_width")
        return origins, [*stages, {"ast_path": path, "mode": "concatenate", "result_type": node["type"]}]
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
        origins, stages = compose(argument, path + "/arguments/0", resolve, raw, declared, depth + 1)
        return origins, [*stages, {"ast_path": path, "mode": callee, "result_type": node["type"]}]
    require(name == "Conversion" and isinstance(node.get("operand"), dict), "unsupported_packed_rhs_node")
    operand = node["operand"]
    origins, stages = compose(operand, path + "/operand", resolve, raw, declared, depth + 1)
    mode, positions = apply(origins, packed_shape(operand), typ, ZERO)
    return positions, [*stages, {"ast_path": path, "mode": mode, "result_type": node["type"]}]


def audit_packed_casts(ast, index, rows):
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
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
            origins, stages = compose(rhs, path + "/right", resolve, raw, declared)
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
        require(counts["source_coordinates"] + counts["zero_coordinates"] <= MAX_COORDINATES,
                "packed_cast_coordinate_budget")
    return {"schema_version": 1, "scope": "local_binary_packed_rhs_bit_origins",
            "model_domain": "defined_binary_inputs_only", "items": items, "counts": dict(counts, sites=len(items)),
            "historical_graph_promoted": False, "functional_influence": "not_proven"}
