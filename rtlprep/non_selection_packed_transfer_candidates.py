"""Assignment-local copies and binary fills of two-dimensional packed words."""
from collections import Counter

from .array_dependencies import Unsupported, layout
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, require
from .local_packed_members import coordinates
from .non_selection_literal_candidates import decode
from .symbols import SignalResolver
from .typed_layout import raw_layouts

KINDS = {"NamedValue", "UnbasedUnsizedIntegerLiteral"}


def packed_layout(dtype):
    parsed = layout(dtype)
    return parsed if parsed is not None and parsed[0] == "logic" and len(parsed[1]) == 2 and not parsed[2] else None


def in_scope(node):
    return node["right"].get("kind") in KINDS and packed_layout(node["left"].get("type")) is not None


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    nonblocking = node.get("isNonBlocking")
    require((context in ("continuous", "AlwaysComb") and nonblocking is False)
            or (context == "AlwaysFF" and nonblocking is True), "unsupported_packed_transfer_context")
    require(lhs.get("kind") == "NamedValue", "not_named_packed_transfer_target")
    dtype = lhs.get("type")
    require(node.get("kind") == "Assignment" and node.get("op") is None
            and node.get("timingControl") is None and in_scope(node)
            and dtype == node.get("type") == rhs.get("type"), "packed_transfer_type_disagreement")
    target = resolve(lhs)
    require(target is not None and raw.get(target) == dtype and "constant" not in lhs,
            "unproven_packed_transfer_target")
    positions = [list(pair) for pair in coordinates(dtype)]
    if rhs["kind"] == "NamedValue":
        name = resolve(rhs)
        require(name is not None and name != target and raw.get(name) == dtype and "constant" not in rhs,
                "unproven_or_aliased_packed_source")
        source = {"signal": name, "type": dtype}
        lanes = [{"target_indices": ij, "source_indices": ij} for ij in positions]
    else:
        bits = decode(rhs.get("value"), len(positions), "logic")
        require(set(bits) in ({"0"}, {"1"}), "not_uniform_binary_packed_fill")
        if "constant" in rhs:
            require(decode(rhs["constant"], len(positions), "logic") == bits, "packed_fill_tag_disagreement")
        source = {"fill": int(bits[0])}
        lanes = [{"target_indices": ij, "literal_bit": int(bit)} for ij, bit in zip(positions, bits)]
    return {
        "target": {"signal": target, "type": dtype}, "source": source, "coordinates": lanes,
        "declared_axes": [list(axis) for axis in packed_layout(dtype)[1]],
        "coordinate_order": "least_significant_first_rightmost_axis_fastest",
        "nonblocking": nonblocking, "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
    }


def audit_packed_transfers(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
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
            candidate = expand(node, row["context"], lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        if "signal" in candidate["source"]:
            pairs += len(candidate["coordinates"])
        else:
            values += len(candidate["coordinates"])
        require(pairs + values <= MAX_COORDINATES, "non-selection packed transfer coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_exact_two_axis_packed_transfers",
        "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                                   "refused": sum(refusals.values()), "source_target_pairs": pairs,
                                   "literal_coordinates": values, "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
