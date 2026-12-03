"""Assignment-local conversions of package enum members to their packed base."""

from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import MAX_COORDINATES, enum_definition, expand as expand_conversion
from .omitted_enum_mux_candidates import package_enum_path
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts


def in_scope(row):
    return row["non_conversion_kind"] == "NamedValue" and len(row["conversions"]) == 1


def expand(ast, row, resolve, raw, types):
    node = at(ast, row["ast_path"])
    require(node["left"].get("kind") == "NamedValue", "not_named_enum_encoding_target")
    rhs = node["right"]
    require(rhs.get("kind") == "Conversion" and isinstance(rhs.get("operand"), dict)
            and rhs["operand"].get("kind") == "NamedValue", "not_single_named_conversion")
    leaf = rhs["operand"]
    source = enum_definition(leaf.get("type"), types)
    require(source is not None, "not_package_enum_source")
    result = expand_conversion(node, row["context"], types, resolve, raw, {}, {})
    require(result["family"] == "enum_constant", "not_constant_enum_encoding")
    _, definition = source
    declaration = package_enum_path(ast, definition)
    address, _ = leaf["symbol"].split(" ", 1)
    member_index = next(i for i, current in enumerate(definition["members"]) if str(current["addr"]) == address)
    return {
        **result,
        "enum_declaration_ast_path": declaration,
        "enum_member_ast_path": f"{declaration}/members/{member_index}",
        "observation": "rhs_value_at_assignment_evaluation",
    }


def audit_encodings(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw, types = raw_layouts(index), Types(ast)
    require(not types.truncated, "enum package type budget")
    items, refusals = [], Counter()
    coordinates = 0
    for row in remaining:
        if not in_scope(row):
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
        require(coordinates <= MAX_COORDINATES, "non-selection encoded enum coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_package_enum_member_to_binary_base",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "value_coordinates": coordinates,
                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }
