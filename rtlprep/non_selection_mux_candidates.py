"""Assignment-local binary mux of three exact named logic signals (PR166)."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_literal_candidates import LOGIC_VALUE
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def in_scope(expr):
    if expr.get("kind") != "ConditionalOp":
        return False
    conditions = expr.get("conditions")
    return (isinstance(conditions, list) and len(conditions) == 1
            and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"}
            and all(isinstance(e, dict) and e.get("kind") == "NamedValue"
                    for e in (conditions[0]["expr"], expr.get("left"), expr.get("right"))))


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(context in ("continuous", "AlwaysComb"), "unsupported_mux_context")
    require(node.get("kind") == "Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_mux_assignment")
    require(lhs.get("kind") == "NamedValue" and in_scope(rhs), "not_direct_named_mux")
    sel, yes, no = rhs["conditions"][0]["expr"], rhs["left"], rhs["right"]
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ)
            and typ == node.get("type") == rhs.get("type") == yes.get("type") == no.get("type")
            and sel.get("type") == "logic", "mux_type_disagreement")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    target, select, when_true, when_false = (endpoint(e, resolve, raw) for e in (lhs, sel, yes, no))
    require(len({x["signal"] for x in (target, select, when_true, when_false)}) == 4,
            "aliased_mux_endpoints_outside_scope")
    return {
        "target": target, "select": select, "when_true": when_true, "when_false": when_false,
        "coordinates": [{"target_bit": dst, "select_bit": 0, "true_bit": a, "false_bit": b}
                        for dst, a, b in zip(target["bits_lsb_first"], when_true["bits_lsb_first"],
                                             when_false["bits_lsb_first"])],
        "binary_truth_table": {"000": "0", "001": "1", "010": "0", "011": "1",
                               "100": "0", "101": "0", "110": "1", "111": "1"},
        "table_input_order": ["select", "when_true", "when_false"],
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_muxes(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    items, refusals, coordinates = [], Counter(), 0
    for row in remaining:
        if row["non_conversion_kind"] != "ConditionalOp" or not in_scope(at(ast, row["non_conversion_ast_path"])):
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
        require(coordinates <= MAX_COORDINATES, "non-selection mux coordinate budget")
    return {"schema_version": 1, "scope": "non_selection_direct_named_binary_mux",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
            "refused": sum(refusals.values()), "output_coordinates": coordinates,
            "refusals_by_reason": dict(refusals)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
