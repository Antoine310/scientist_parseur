"""Assignment-local binary mux with an exact equality/inequality condition."""
from collections import Counter

from .arithmetic_range_candidates import package_bounds
from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_equality_candidates import comparison, in_scope as comparison_scope, package_operand
from .non_selection_literal_candidates import LOGIC_VALUE
from .parameter_mux_candidates import inventory
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts


def in_scope(expr):
    if expr.get("kind") != "ConditionalOp":
        return False
    conditions = expr.get("conditions")
    return (isinstance(conditions, list) and len(conditions) == 1
            and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"}
            and isinstance(conditions[0]["expr"], dict) and comparison_scope(conditions[0]["expr"])
            and all(isinstance(expr.get(key), dict)
                    and (expr[key].get("kind") == "NamedValue" or literal_leaf(expr[key]))
                    for key in ("left", "right")))


def expand(ast, row, resolve, raw, types, params, locals_):
    path = row["ast_path"]
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    require(row["context"] in ("continuous", "AlwaysComb") and node.get("isNonBlocking") is False,
            "unsupported_compared_mux_context")
    require(node.get("kind") == "Assignment" and node.get("op") is None
            and node.get("timingControl") is None and in_scope(rhs), "unsupported_compared_mux_assignment")
    yes, no = rhs["left"], rhs["right"]
    dtype = lhs.get("type")
    require(isinstance(dtype, str) and LOGIC_VALUE.fullmatch(dtype)
            and dtype == node.get("type") == rhs.get("type") == yes.get("type") == no.get("type"),
            "compared_mux_type_disagreement")
    require("constant" not in rhs, "constant_tag_outside_dynamic_scope")
    target = endpoint(lhs, resolve, raw)
    bits = target["bits_lsb_first"]

    def arm(expr):
        if literal_leaf(expr):
            return constant_value(expr, len(bits))
        if resolve(expr) is not None:
            return endpoint(expr, resolve, raw)
        return package_operand(expr, len(bits), params, locals_)

    guard = comparison(ast, path, rhs["conditions"][0]["expr"], resolve, raw, types, params, locals_)
    arms = [arm(yes), arm(no)]
    names = [e.get("signal") for e in (*arms, guard["left"], guard["right"])]
    require(target["signal"] not in names, "compared_mux_target_alias")

    def lane(branch, bit):
        idx = branch["bits_lsb_first"][bit]
        return {"source_bit": idx} if "signal" in branch else {"literal_bit": idx}

    return {
        "target": target, "condition": guard, "condition_rhs_path": "/conditions/0/expr",
        "when_true": arms[0], "when_false": arms[1],
        "coordinates": [{"target_bit": dst, "when_true": lane(arms[0], bit), "when_false": lane(arms[1], bit)}
                        for bit, dst in enumerate(bits)],
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_compared_muxes(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    types, params = Types(ast), package_bounds(ast)
    _, locals_ = inventory(ast)
    require(not types.truncated, "comparison_type_budget")
    items, refusals = [], Counter()
    outputs = condition_pairs = 0
    for row in remaining:
        if not in_scope(at(ast, row["non_conversion_ast_path"])):
            continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            candidate = expand(ast, row, lambda e: resolver.resolve_exact(owner, e), raw, types, params, locals_)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        outputs += len(candidate["coordinates"])
        condition_pairs += candidate["condition"]["width"]
        require(outputs + condition_pairs <= MAX_COORDINATES, "non-selection compared mux coordinate budget")
    return {
        "schema_version": 1, "scope": "non_selection_binary_mux_with_equality_condition",
        "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                                   "refused": sum(refusals.values()), "output_coordinates": outputs,
                                   "condition_coordinate_pairs": condition_pairs, "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
