"""Assignment-local binary muxes with a resolved nominal enum result."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .enum_conversion_candidates import enum_table
from .non_selection_enum_transfer_candidates import MAX_TRANSFER_WIDTH
from .non_selection_mux_candidates import in_scope as named_mux
from .omitted_enum_mux_candidates import LOCAL_ENUM, branch, enum_result
from .symbols import SignalResolver
from .typed_layout import TOKEN, Types, raw_layouts


def in_scope(node):
    lhs, rhs = node["left"], node["right"]
    typ = lhs.get("type")
    return (lhs.get("kind") == "NamedValue" and named_mux(rhs) and isinstance(typ, str)
            and bool(TOKEN.fullmatch(typ) or LOCAL_ENUM.fullmatch(typ)))


def expand(ast, row, resolve, raw, types):
    path = row["ast_path"]
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    require(row["context"] in ("continuous", "AlwaysComb") and node.get("isNonBlocking") is False,
            "unsupported_enum_mux_context")
    require(in_scope(node) and node.get("kind") == "Assignment" and node.get("type") == lhs.get("type")
            and node.get("op") is None and node.get("timingControl") is None and "constant" not in rhs,
            "unsupported_enum_mux_assignment")
    cond = rhs["conditions"][0]["expr"]
    require(cond.get("type") == "logic", "enum_mux_condition_not_scalar")
    select = endpoint(cond, resolve, raw)
    target = resolve(lhs)
    require(target is not None and raw.get(target) == lhs["type"] and "constant" not in lhs,
            "unproven_enum_mux_target")
    name, definition, declaration_path = enum_result(ast, path, lhs["type"], rhs.get("type"), types)
    base = definition.get("baseType")
    table_input = {**definition, "baseType": "logic[0:0]"} if base == "logic" else definition
    _, width, table = enum_table(table_input, max_width=MAX_TRANSFER_WIDTH)

    def arm(expr):
        _, decl, _ = enum_result(ast, path, lhs["type"], expr.get("type"), types)
        require(decl is definition, "enum_mux_arm_identity_disagreement")
        signal = resolve(expr)
        if signal is not None:
            require(raw.get(signal) == expr["type"] and signal != target and "constant" not in expr,
                    "unproven_or_aliased_enum_mux_operand")
            return {"signal": signal, "bits_lsb_first": list(range(width))}
        member = branch(expr, expr["type"], resolve, table, width)
        addr, _ = expr["symbol"].split(" ", 1)
        ordinal = next(i for i, current in enumerate(definition["members"]) if str(current["addr"]) == addr)
        return {**member, "enum_member_ast_path": f"{declaration_path}/members/{ordinal}"}

    yes, no = arm(rhs["left"]), arm(rhs["right"])
    require(target != select["signal"], "enum_mux_target_alias")

    def lane(value, bit):
        return {"source_bit": bit} if "signal" in value else {"literal_bit": (value["value"] >> bit) & 1}

    return {
        "target": {"signal": target, "bits_lsb_first": list(range(width))},
        "select": select, "when_true": yes, "when_false": no,
        "enum_type": name, "base_type": base, "enum_declaration_ast_path": declaration_path,
        "coordinates": [{"target_bit": bit, "select_bit": 0, "when_true": lane(yes, bit),
                         "when_false": lane(no, bit)} for bit in range(width)],
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
    }


def audit_enum_muxes(ast, index, remaining):
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "enum_mux_type_budget")
    items, refusals = [], Counter()
    coordinate_count = 0
    for row in remaining:
        node = at(ast, row["ast_path"])
        if not in_scope(node):
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            candidate = expand(ast, row, lambda e: resolver.resolve_exact(owner, e), raw, types)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        coordinate_count += len(candidate["coordinates"])
        require(coordinate_count <= MAX_COORDINATES, "non-selection enum mux coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_exact_enum_mux",
        "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                                   "refused": sum(refusals.values()), "output_coordinates": coordinate_count,
                                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
