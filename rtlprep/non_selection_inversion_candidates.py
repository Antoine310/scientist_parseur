"""Binary local inversions of exact scalar or packed named logic signals."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_literal_candidates import LOGIC_VALUE
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(context in ("continuous", "AlwaysComb"), "unsupported_inversion_context")
    require(node.get("kind") == "Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_inversion_assignment")
    require(lhs.get("kind") == "NamedValue" and rhs.get("kind") == "UnaryOp",
            "not_direct_inversion_assignment")
    op = rhs.get("op")
    require(op in ("BitwiseNot", "LogicalNot"), "unsupported_unary_operator")
    leaf = rhs.get("operand")
    require(isinstance(leaf, dict) and leaf.get("kind") == "NamedValue",
            "not_direct_named_operand")
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ)
            and typ == node.get("type") == rhs.get("type") == leaf.get("type"),
            "inversion_type_disagreement")
    require(op != "LogicalNot" or typ == "logic", "not_scalar_logical_not")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    source, target = endpoint(leaf, resolve, raw), endpoint(lhs, resolve, raw)
    require(source["signal"] != target["signal"], "self_inversion_outside_scope")
    return {
        "operator": op, "source": source, "target": target,
        "inverted_pairs": [{"target_bit": dst, "source_bit": src}
                           for dst, src in zip(target["bits_lsb_first"], source["bits_lsb_first"])],
        "binary_truth_table": {"0": "1", "1": "0"},
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_inversions(ast, index, remaining):
    resolver = SignalResolver(ast, index)
    raw = raw_layouts(index)
    items, refusals = [], Counter()
    coordinates = 0
    for row in remaining:
        if row["non_conversion_kind"] != "UnaryOp":
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            require(isinstance(owner, str), "unproven_instance")
            candidate = expand(at(ast, row["ast_path"]), row["context"],
                               lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        coordinates += len(candidate["inverted_pairs"])
        require(coordinates <= MAX_COORDINATES, "non-selection inversion coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_direct_named_binary_inversions",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "inverted_positions": coordinates,
                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
