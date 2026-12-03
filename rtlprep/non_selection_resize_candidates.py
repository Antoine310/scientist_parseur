"""Assignment-local width changes of direct integral names and binary literals."""

from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, position_map, require, shape
from .non_selection_literal_candidates import BIT_VECTOR, decode
from .state_conversion_candidates import domain
from .symbols import SignalResolver
from .typed_layout import raw_layouts

LEAVES = frozenset(("NamedValue", "IntegerLiteral"))


def in_scope(row):
    return row["non_conversion_kind"] in LEAVES and len(row["conversions"]) == 1


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(lhs.get("kind") == "NamedValue", "not_named_resize_target")
    leaf = rhs.get("operand")
    require(rhs.get("kind") == "Conversion" and isinstance(leaf, dict) and leaf.get("kind") in LEAVES,
            "not_direct_integral_resize")
    typ = lhs.get("type")
    require(domain(typ) == "logic", "unsupported_resize_target_layout")
    require(node.get("kind") == "Assignment" and node.get("type") == typ == rhs.get("type")
            and node.get("op") is None and node.get("timingControl") is None
            and type(node.get("isNonBlocking")) is bool, "unsupported_resize_assignment")
    nonblocking = node["isNonBlocking"]
    require(context in ("continuous", "AlwaysComb", "AlwaysFF", "AlwaysLatch")
            and (context != "continuous" or not nonblocking), "unsupported_resize_context")
    target = endpoint(lhs, resolve, raw)
    target_bits = target["bits_lsb_first"]
    source_shape, dest_shape = shape(leaf), shape(lhs)
    source_width = source_shape[0] - source_shape[1] + 1
    dest_width = len(target_bits)
    require(source_width != dest_width, "no_width_change")
    common = {"target": target, "nonblocking": nonblocking,
              "observation": "rhs_value_at_assignment_evaluation",
              "guard_feasibility": "not_proven", "permanent_constant": "not_inferred",
              "model_domain": "defined_binary_inputs_only"}

    if leaf["kind"] == "NamedValue":
        require(domain(leaf.get("type")) == "logic", "unsupported_resize_source_layout")
        require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
        source = endpoint(leaf, resolve, raw)
        mode, positions = position_map(source_shape, dest_shape)
        pairs = [{"target_bit": dst, "source_bit": source["bits_lsb_first"][src]}
                 for dst, src in zip(target_bits, positions) if src is not None]
        zeros = [dst for dst, src in zip(target_bits, positions) if src is None]
        return {**common, "mode": mode, "source": source, "pairs": pairs, "zero_fill_bits": zeros}

    require(BIT_VECTOR.fullmatch(leaf["type"]) is not None and not dest_shape[2],
            "not_unsigned_binary_literal_resize")
    literal = decode(leaf.get("value"), source_width, "bit")
    if "constant" in leaf:
        require(decode(leaf["constant"], source_width, "bit") == literal, "resize_literal_tag_disagreement")
    values = literal[:dest_width] + ["0"] * max(0, dest_width - source_width)
    if "constant" in rhs:
        require(decode(rhs["constant"], dest_width, "logic") == values, "resize_literal_tag_disagreement")
    return {**common, "mode": "zero_extend" if dest_width > source_width else "truncate_msb",
            "source_literal_type": leaf["type"], "values_lsb_first": values}


def audit_resizes(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items, refusals = [], Counter()
    pairs = zero = literals = 0
    for row in remaining:
        if not in_scope(row):
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            candidate = expand(at(ast, row["ast_path"]), row["context"],
                               lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        pairs += len(candidate.get("pairs", ()))
        zero += len(candidate.get("zero_fill_bits", ()))
        literals += len(candidate.get("values_lsb_first", ()))
        require(pairs + zero + literals <= MAX_COORDINATES, "non-selection resize coordinate budget")
    return {
        "schema_version": 1,
        "scope": "non_selection_direct_integral_width_changes",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "named_pairs": pairs, "zero_fill_coordinates": zero,
                   "literal_coordinates": literals, "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False,
        "design_coverage": "not_measured",
        "functional_influence": "not_proven",
    }
