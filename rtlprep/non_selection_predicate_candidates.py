"""Assignment-local scalar Boolean compositions of exact comparisons."""
from collections import Counter

from .arithmetic_range_candidates import package_bounds
from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_binary_gate_candidates import TABLES
from .non_selection_equality_candidates import comparison, in_scope as is_comparison
from .non_selection_scalar_tree_candidates import MAX_NODES, UNARY
from .parameter_mux_candidates import inventory
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts

MAX_PREDICATE_ENUM_WIDTH = 16


def terms(expr, path, budget):
    budget[0] -= 1
    require(budget[0] >= 0, "predicate_node_budget")
    require(isinstance(expr, dict) and expr.get("type") == "logic", "not_composed_scalar_predicate")
    kind, op = expr.get("kind"), expr.get("op")
    if kind == "NamedValue" or is_comparison(expr):
        return [(path, expr, "input" if kind == "NamedValue" else "compare")]
    if kind == "UnaryOp" and op in UNARY:
        children = ("operand",)
    elif kind == "BinaryOp" and op in TABLES:
        children = ("left", "right")
    else:
        raise Unsupported("not_composed_scalar_predicate")
    result = []
    for key in children:
        result.extend(terms(expr.get(key), path + "/" + key, budget))
    return [*result, (path, expr, "gate")]


def audit_predicates(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    types, params = Types(ast), package_bounds(ast)
    _, locals_ = inventory(ast)
    require(not types.truncated, "comparison_type_budget")
    items, refusals, counts = [], Counter(), Counter()
    for row in remaining:
        leaf = at(ast, row["non_conversion_ast_path"])
        if leaf.get("op") not in TABLES.keys() | UNARY:
            continue
        exceeded = False
        try:
            program = terms(leaf, "", [MAX_NODES])
        except Unsupported as exc:
            if str(exc) != "predicate_node_budget":
                continue
            exceeded = True
        else:
            if not any(role == "compare" for _, _, role in program):
                continue

        receipt = dict(row)
        items.append(receipt)
        owner, path = row["instance"], row["ast_path"]
        node = at(ast, path)
        nonblocking = node.get("isNonBlocking")

        def resolve(expr):
            return resolver.resolve_exact(owner, expr)

        try:
            require(not exceeded, "predicate_node_budget")
            require((row["context"] in ("continuous", "AlwaysComb") and nonblocking is False)
                    or (row["context"] == "AlwaysFF" and nonblocking is True),
                    "unsupported_predicate_context")
            require(node.get("kind") == "Assignment" and node.get("op") is None
                    and node.get("timingControl") is None and node.get("type") == node["left"].get("type") == "logic"
                    and node["right"] is leaf, "unsupported_predicate_assignment")
            target = endpoint(node["left"], resolve, raw)
            postfix = []
            signals = set()
            for subpath, expr, role in program:
                require("constant" not in expr, "constant_tag_outside_dynamic_scope")
                if role == "input":
                    entry = {"input": endpoint(expr, resolve, raw)}
                    signals.add(entry["input"]["signal"])
                elif role == "compare":
                    model = comparison(ast, path, expr, resolve, raw, types, params, locals_,
                                       max_enum_width=MAX_PREDICATE_ENUM_WIDTH)
                    entry = {"comparison": model}
                    signals.update(part["signal"] for part in (model["left"], model["right"]) if "signal" in part)
                else:
                    entry = {"operator": expr["op"]}
                postfix.append({"rhs_path": subpath, **entry})
            require(target["signal"] not in signals, "predicate_target_alias")
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = {
            "target": target, "postfix": postfix, "runtime_signals": sorted(signals),
            "nonblocking": nonblocking, "model_domain": "defined_binary_inputs_only",
            "observation": "rhs_at_assignment_evaluation_not_final_target",
            "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        }
        counts.update(role for _, _, role in program)
        require(sum(counts.values()) <= MAX_COORDINATES, "non-selection predicate program budget")
    return {
        "schema_version": 1, "scope": "non_selection_composed_binary_predicates",
        "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
                                   "refused": sum(refusals.values()), "instructions": dict(counts),
                                   "refusals_by_reason": dict(refusals)},
        "historical_graph_promoted": False, "new_historical_edges": 0,
        "design_coverage": "not_measured", "functional_influence": "not_proven",
    }
