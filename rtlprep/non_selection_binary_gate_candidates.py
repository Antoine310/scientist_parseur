"""Local binary gates on exact named logic signals, without timing claims."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_literal_candidates import LOGIC_VALUE
from .symbols import SignalResolver
from .typed_layout import raw_layouts

TABLES = {
    "BinaryAnd": ("0", "0", "0", "1"),
    "LogicalAnd": ("0", "0", "0", "1"),
    "BinaryOr": ("0", "1", "1", "1"),
    "LogicalOr": ("0", "1", "1", "1"),
    "BinaryXor": ("0", "1", "1", "0"),
}


def in_scope(leaf):
    return (leaf.get("kind") == "BinaryOp" and leaf.get("op") in TABLES
            and all(isinstance(leaf.get(key), dict) and leaf[key].get("kind") == "NamedValue"
                    for key in ("left", "right")))


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(context in ("continuous", "AlwaysComb"), "unsupported_gate_context")
    require(node.get("kind") == "Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_gate_assignment")
    require(lhs.get("kind") == "NamedValue" and in_scope(rhs), "not_direct_named_binary_gate")
    left, right = rhs["left"], rhs["right"]
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ)
            and typ == node.get("type") == rhs.get("type") == left.get("type") == right.get("type"),
            "gate_type_disagreement")
    op = rhs["op"]
    require(op not in ("LogicalAnd", "LogicalOr") or typ == "logic", "not_scalar_logical_gate")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    a, b, target = (endpoint(expr, resolve, raw) for expr in (left, right, lhs))
    require(target["signal"] not in (a["signal"], b["signal"]), "self_gate_outside_scope")
    require(a["signal"] != b["signal"], "aliased_gate_operands_outside_scope")
    return {
        "operator": op, "left": a, "right": b, "target": target,
        "coordinates": [{"target_bit": dst, "left_bit": x, "right_bit": y}
                        for dst, x, y in zip(target["bits_lsb_first"], a["bits_lsb_first"], b["bits_lsb_first"])],
        "binary_truth_table": dict(zip(("00", "01", "10", "11"), TABLES[op])),
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_binary_gates(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    items, refusals = [], Counter()
    coordinates = 0
    for row in remaining:
        if row["non_conversion_kind"] != "BinaryOp" or not in_scope(at(ast, row["non_conversion_ast_path"])):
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
        coordinates += len(candidate["coordinates"])
        require(coordinates <= MAX_COORDINATES, "non-selection gate coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_direct_named_binary_gates",
        "items": items,
        "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                   "refused": sum(refusals.values()), "output_coordinates": coordinates,
                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
