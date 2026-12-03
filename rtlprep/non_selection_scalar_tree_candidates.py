"""Assignment-local binary truth tables for composed scalar logic expressions."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .non_selection_binary_gate_candidates import TABLES
from .symbols import SignalResolver
from .typed_layout import raw_layouts

UNARY = {"LogicalNot", "BitwiseNot"}
MAX_NODES = 63
MAX_INPUTS = 9


def tree(expr, budget):
    budget[0] -= 1
    require(budget[0] >= 0, "scalar_tree_node_budget")
    require(isinstance(expr, dict), "not_named_scalar_tree")
    kind, op = expr.get("kind"), expr.get("op")
    if kind == "NamedValue":
        return expr, ()
    if kind == "UnaryOp" and op in UNARY:
        return expr, (tree(expr.get("operand"), budget),)
    if kind == "BinaryOp" and op in TABLES:
        return expr, tuple(tree(expr.get(key), budget) for key in ("left", "right"))
    raise Unsupported("not_named_scalar_tree")


def binary_tree_model(expr, resolve, raw, *, target=None, min_operators=1):
    """Report the binary truth table and exact reads of a scalar expression."""
    expression = tree(expr, [MAX_NODES])
    inputs = {}
    program = []

    def emit(entry, path):
        value, children = entry
        require(value.get("type") == "logic", "scalar_tree_type_disagreement")
        require("constant" not in value, "constant_tag_outside_dynamic_scope")
        if not children:
            terminal = endpoint(value, resolve, raw)
            name = terminal["signal"]
            require(name != target, "aliased_scalar_tree_target")
            inputs[name] = terminal
            program.append({"rhs_path": path, "signal": name})
        else:
            keys = ("operand",) if len(children) == 1 else ("left", "right")
            for key, child in zip(keys, children):
                emit(child, path + "/" + key)
            program.append({"rhs_path": path, "operator": value["op"]})

    emit(expression, "")
    require(sum("operator" in term for term in program) >= min_operators, "not_composed_scalar_tree")
    require(len(inputs) <= MAX_INPUTS, "scalar_tree_input_budget")
    names = sorted(inputs)

    def evaluate(mask):
        values = {name: (mask >> i) & 1 for i, name in enumerate(names)}
        stack = []
        for term in program:
            if "signal" in term:
                stack.append(values[term["signal"]])
            elif term["operator"] in UNARY:
                stack[-1] ^= 1
            else:
                right = stack.pop()
                stack[-1] = int(TABLES[term["operator"]][2 * stack[-1] + right])
        return str(stack[0])

    return {"inputs": [inputs[name] for name in names], "postfix": program,
            "output_by_input_mask": "".join(map(evaluate, range(1 << len(names))))}



def expand(node, context, resolve, raw):
    lhs, rhs = node["left"], node["right"]
    nonblocking = node.get("isNonBlocking")
    require((context in ("continuous", "AlwaysComb") and nonblocking is False)
            or (context == "AlwaysFF" and nonblocking is True), "unsupported_scalar_tree_context")
    require(node.get("kind") == "Assignment" and node.get("op") is None
            and node.get("timingControl") is None, "unsupported_scalar_tree_assignment")
    require(lhs.get("kind") == "NamedValue" and node.get("type") == lhs.get("type") == "logic",
            "scalar_tree_type_disagreement")
    target = endpoint(lhs, resolve, raw)
    model = binary_tree_model(rhs, resolve, raw, target=target["signal"], min_operators=2)
    return {
        "target": target, **model,
        "nonblocking": nonblocking, "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }



def audit_scalar_trees(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    items, refusals = [], Counter()
    valuations = 0
    for row in remaining:
        if row["non_conversion_kind"] not in ("BinaryOp", "UnaryOp"):
            continue
        leaf = at(ast, row["non_conversion_ast_path"])
        if leaf.get("op") not in TABLES.keys() | UNARY:
            continue
        budget = [MAX_NODES]
        try:
            tree(leaf, budget)
        except Unsupported as exc:
            if str(exc) != "scalar_tree_node_budget":
                continue
        else:
            # Unary and binary expression trees with two nodes or fewer have
            # no composition. A three-node tree can be a single binary gate.
            if not any(isinstance(leaf.get(k), dict) and leaf[k].get("kind") != "NamedValue"
                       for k in ("left", "right", "operand")):
                continue
        receipt = dict(row)
        items.append(receipt)
        owner = row["instance"]
        try:
            require(isinstance(owner, str), "unproven_instance")
            require(not row["conversions"], "not_direct_scalar_tree")
            candidate = expand(at(ast, row["ast_path"]), row["context"],
                               lambda e: resolver.resolve_exact(owner, e), raw)
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = candidate
        valuations += len(candidate["output_by_input_mask"])
        require(valuations <= MAX_COORDINATES, "non-selection scalar tree valuation budget")
    return {"schema_version": 1, "scope": "non_selection_composed_scalar_boolean",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
            "refused": sum(refusals.values()), "valuations": valuations,
            "refusals_by_reason": dict(refusals)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
