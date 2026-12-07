"""Assignment-local binary transfers between exactly resolved enum types."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, require
from .enum_conversion_candidates import enum_table
from .omitted_enum_mux_candidates import LOCAL_ENUM, branch, enum_result
from .symbols import SignalResolver
from .typed_layout import TOKEN, Types, raw_layouts

MAX_TRANSFER_WIDTH = 16


def in_scope(node):
    lhs, rhs = node["left"], node["right"]
    dtype = lhs.get("type")
    return (lhs.get("kind") == rhs.get("kind") == "NamedValue" and isinstance(dtype, str)
            and bool(TOKEN.fullmatch(dtype) or LOCAL_ENUM.fullmatch(dtype)))


def expand(ast, row, resolve, raw, types):
    path = row["ast_path"]
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    nonblocking = node.get("isNonBlocking")
    require((row["context"] in ("continuous", "AlwaysComb") and nonblocking is False)
            or (row["context"] == "AlwaysFF" and nonblocking is True), "unsupported_enum_transfer_context")
    require(in_scope(node) and node.get("kind") == "Assignment" and node.get("type") == lhs.get("type")
            and node.get("op") is None and node.get("timingControl") is None, "unsupported_enum_transfer_assignment")
    target = resolve(lhs)
    require(target is not None and raw.get(target) == lhs["type"] and "constant" not in lhs,
            "unproven_enum_transfer_target")
    name, definition, declaration_path = enum_result(ast, path, lhs["type"], rhs.get("type"), types)
    base = definition.get("baseType")
    table_input = {**definition, "baseType": "logic[0:0]"} if base == "logic" else definition
    _, width, table = enum_table(table_input, max_width=MAX_TRANSFER_WIDTH)
    bits = list(range(width))
    source = resolve(rhs)
    if source is not None:
        require(source != target and raw.get(source) == rhs["type"] and "constant" not in rhs,
                "unproven_or_aliased_enum_transfer_source")
        origin = {"signal": source, "bits_lsb_first": bits}
        coordinates = [{"target_bit": bit, "source_bit": bit} for bit in bits]
    else:
        member = branch(rhs, rhs["type"], resolve, table, width)
        address, _ = rhs["symbol"].split(" ", 1)
        ordinal = next(i for i, current in enumerate(definition["members"]) if str(current["addr"]) == address)
        origin = {**member, "enum_member_ast_path": f"{declaration_path}/members/{ordinal}"}
        coordinates = [{"target_bit": bit, "literal_bit": (member["value"] >> bit) & 1} for bit in bits]
    return {
        "target": {"signal": target, "bits_lsb_first": bits}, "source": origin, "coordinates": coordinates,
        "enum_type": name, "base_type": base, "enum_declaration_ast_path": declaration_path,
        "nonblocking": nonblocking, "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
    }


def audit_enum_transfers(ast, index, remaining):
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "enum transfer type budget")
    items, refusals = [], Counter()
    pairs = values = 0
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
        if "signal" in candidate["source"]:
            pairs += len(candidate["coordinates"])
        else:
            values += len(candidate["coordinates"])
        require(pairs + values <= MAX_COORDINATES, "non-selection enum transfer coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_exact_enum_transfers",
        "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                                   "refused": sum(refusals.values()), "source_target_pairs": pairs,
                                   "literal_coordinates": values, "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
