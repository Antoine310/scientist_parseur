"""Direct assignment-local binary encodings of exactly resolved enum members."""

from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import MAX_COORDINATES, enum_table
from .omitted_enum_mux_candidates import LOCAL_ENUM, branch, enum_result
from .symbols import SignalResolver
from .typed_layout import TOKEN, Types, raw_layouts


def expand(ast, row, resolve, raw, types):
    path = row["ast_path"]
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    require(lhs.get("kind") == rhs.get("kind") == "NamedValue", "not_direct_named_enum_assignment")
    target_type = lhs.get("type")
    require(isinstance(target_type, str) and (TOKEN.fullmatch(target_type) or LOCAL_ENUM.fullmatch(target_type)),
            "not_serialized_enum_target")
    require(node.get("kind") == "Assignment" and node.get("type") == target_type
            and node.get("op") is None and node.get("timingControl") is None
            and type(node.get("isNonBlocking")) is bool, "unsupported_enum_assignment")
    nonblocking = node["isNonBlocking"]
    context = row["context"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_enum_assignment_context")
    target = resolve(lhs)
    require(target is not None and raw.get(target) == target_type and "constant" not in lhs,
            "unproven_enum_target")
    name, definition, declaration_path = enum_result(ast, path, target_type, rhs.get("type"), types)
    base, width, table = enum_table(definition)
    member = branch(rhs, rhs.get("type"), resolve, table, width)
    address, _ = rhs["symbol"].split(" ", 1)
    member_index = next(i for i, current in enumerate(definition["members"]) if str(current["addr"]) == address)
    return {
        "target": {"signal": target, "enum_type": name, "base_type": base, "bits_lsb_first": list(range(width))},
        "member": member,
        "enum_declaration_ast_path": declaration_path,
        "enum_member_ast_path": f"{declaration_path}/members/{member_index}",
        "values_lsb_first": [str((member["value"] >> bit) & 1) for bit in range(width)],
        "nonblocking": nonblocking,
        "observation": "rhs_value_at_assignment_evaluation",
        "guard_feasibility": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_enum_values(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw, types = raw_layouts(index), Types(ast)
    require(not types.truncated, "enum package type budget")
    items, refusals = [], Counter()
    coordinates = 0
    for row in remaining["items"]:
        if row["non_conversion_kind"] != "NamedValue":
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
        coordinates += len(candidate["values_lsb_first"])
        require(coordinates <= MAX_COORDINATES, "non-selection enum coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_direct_named_enum_member_values",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "value_coordinates": coordinates,
                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }
