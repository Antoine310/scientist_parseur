"""Assignment-local binary multiplexers with at least one literal branch."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_literal_candidates import LOGIC_VALUE
from .symbols import SignalResolver
from .typed_layout import raw_layouts


def in_scope(expr):
    if expr.get("kind") != "ConditionalOp":
        return False
    conditions = expr.get("conditions")
    if not (isinstance(conditions, list) and len(conditions) == 1
            and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"}
            and isinstance(conditions[0]["expr"], dict)
            and conditions[0]["expr"].get("kind") == "NamedValue"):
        return False
    arms = (expr.get("left"), expr.get("right"))
    return (any(literal_leaf(arm) for arm in arms)
            and all(isinstance(arm, dict) and (arm.get("kind") == "NamedValue" or literal_leaf(arm))
                    for arm in arms))


def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    require(context in ("continuous", "AlwaysComb"), "unsupported_literal_mux_context")
    require(node.get("kind") == "Assignment" and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None,
            "unsupported_literal_mux_assignment")
    require(lhs.get("kind") == "NamedValue" and in_scope(rhs), "not_direct_literal_mux")
    cond, yes, no = rhs["conditions"][0]["expr"], rhs["left"], rhs["right"]
    typ = lhs.get("type")
    require(isinstance(typ, str) and LOGIC_VALUE.fullmatch(typ)
            and typ == node.get("type") == rhs.get("type") == yes.get("type") == no.get("type")
            and cond.get("type") == "logic", "literal_mux_type_disagreement")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    target, select = (endpoint(expr, resolve, raw) for expr in (lhs, cond))
    bits = target["bits_lsb_first"]
    arms = [endpoint(arm, resolve, raw) if arm["kind"] == "NamedValue" else constant_value(arm, len(bits))
            for arm in (yes, no)]
    signals = [v["signal"] for v in (target, select, *arms) if "signal" in v]
    require(len(signals) == len(set(signals)), "aliased_literal_mux_endpoints")

    def lane(arm, position):
        bit = arm["bits_lsb_first"][position]
        return {"source_bit": bit} if "signal" in arm else {"literal_bit": bit}

    return {
        "target": target, "select": select, "when_true": arms[0], "when_false": arms[1],
        "coordinates": [{"target_bit": bit, "select_bit": 0, "when_true": lane(arms[0], i),
                         "when_false": lane(arms[1], i)} for i, bit in enumerate(bits)],
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_literal_muxes(ast, index, remaining):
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
        require(coordinates <= MAX_COORDINATES, "non-selection literal mux coordinate budget")
    return {"schema_version": 1, "scope": "non_selection_direct_literal_binary_mux",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
            "refused": sum(refusals.values()), "output_coordinates": coordinates,
            "refusals_by_reason": dict(refusals)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
