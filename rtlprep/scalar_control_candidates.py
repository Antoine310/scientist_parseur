"""PR128: bounded scalar control candidates, separate from historical edges.

Two families share exact fixed coordinates and a read-once binary expression
tree. Parameter proof is configuration-specific; inactive coordinates never
become active pairs. No guard, priority, timing, X/Z or global influence claim.
"""
from collections import Counter
from .addition_candidates import result_shape, coordinate_set
from .zero_extended_additions import endpoint
from .comparison_candidates import constant_operand
from .bit_width_literals import literal_width
from .array_dependencies import Unsupported, decompose
from .constant_indices import evaluate, integer_value
from .dynamic_conversion_candidates import at_pointer, require
from .parameter_mux_candidates import PARAM_TYPE, parameter_chain, obj
from .enum_member_writes import SYMBOL
from .residual_audit import syntax
from .shared_capture_preparation import _Preparation

MAX_DEPTH = 8
MAX_NODES = 64
MAX_ROWS = 2000
MAX_COORDINATES = 32768
AND_OR = {"BinaryAnd", "BinaryOr", "LogicalAnd", "LogicalOr"}
LEAVES = {"NamedValue", "ElementSelect", "RangeSelect"}


def tick(budget, depth):
    budget[0] -= 1
    require(budget[0] >= 0 and depth <= MAX_DEPTH, "scalar_control_expression_budget")


def tag(expr, value):
    require("constant" not in expr or integer_value(expr["constant"]) == value,
            "scalar_control_constant_tag_disagreement")


def signed_literal(expr):
    leaf = obj(expr.get("operand"))
    require(expr.get("kind") == "Conversion" and expr.get("type") == PARAM_TYPE
            and leaf.get("kind") == "IntegerLiteral" and leaf.get("type") == "int"
            and literal_width(leaf) == 32,
            "unsupported_parameter_literal")
    v = evaluate(expr, {})
    require(type(v) is int and v in (0, 1), "unsupported_parameter_literal_value")
    return v


def condition_expr(node):
    conditions = node.get("conditions")
    require(isinstance(conditions, list) and len(conditions) == 1
            and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"}
            and isinstance(conditions[0]["expr"], dict), "unsupported_conditional_pattern")
    return conditions[0]["expr"]


def parameter_value(expr, owner, resolve, inv, budget, depth=0, seen=frozenset()):
    tick(budget, depth)
    parents, parameters = inv
    require(owner in parents and expr.get("kind") == "NamedValue"
            and expr.get("type") == PARAM_TYPE and resolve(owner, expr) is None,
            "unsupported_parameter_reference")
    token = expr.get("symbol")
    m = SYMBOL.fullmatch(token) if isinstance(token, str) else None
    require(m is not None, "malformed_parameter_symbol")
    addr, name = m.groups()
    require(addr not in seen, "cyclic_parameter_chain")
    actual, p = parameters.get(addr, (None, {}))
    require(actual == owner and p.get("name") == name and p.get("type") == PARAM_TYPE,
            "unproven_parameter_identity")
    port = (p.get("isPort") is True and p.get("isLocal") is False
            and p.get("isBody") is False)
    local = (p.get("isPort") is False and p.get("isLocal") is True
             and p.get("isBody") is True)
    require(port or local, "unsupported_parameter_declaration")
    init = obj(p.get("initializer"))
    require(init.get("type") == PARAM_TYPE, "parameter_initializer_type_disagreement")
    if port and init.get("kind") == "Conversion":
        literal = signed_literal(init)
        value, chain = parameter_chain(expr, owner, resolve, inv)
        require(value == literal, "parameter_literal_proof_disagreement")
        proof = {"method": "typed_literal_port", "chain": chain}
    elif port and init.get("kind") == "NamedValue":
        parent = parents[owner]
        require(parent is not None, "missing_parameter_parent")
        value, child = parameter_value(init, parent, resolve, inv, budget, depth+1, seen|{addr})
        proof = {"method": "immediate_parent_reference", "source": child}
    elif local and init.get("kind") == "ConditionalOp":
        # Only the exact two-valued localparam form (parameter == literal)?1:0.
        c = condition_expr(init)
        require(c.get("kind") == "BinaryOp" and c.get("op") == "Equality"
                and obj(c.get("left")).get("kind") == "NamedValue"
                and signed_literal(obj(init.get("left"))) == 1
                and signed_literal(obj(init.get("right"))) == 0,
                "unsupported_localparam_initializer")
        value, child = parameter_test(c, owner, resolve, inv, budget, depth+1, seen|{addr})
        tag(init, value)
        proof = {"method": "binary_parameter_conditional_localparam", "condition": child}
    else:
        raise Unsupported("unsupported_parameter_initializer")
    require(integer_value(p.get("value")) == value
            and evaluate(expr, {addr: (name, value)}) == value,
            "parameter_value_or_tag_disagreement")
    return value, {"instance": owner, "parameter": name, "value": value, **proof}


def parameter_test(expr, owner, resolve, inv, budget, depth=0, seen=frozenset()):
    tick(budget, depth)
    k, op = expr.get("kind"), expr.get("op")
    if k == "NamedValue":
        return parameter_value(expr, owner, resolve, inv, budget, depth+1, seen)
    require(expr.get("type") == "logic", "unsupported_parameter_condition_type")
    if k == "UnaryOp" and op == "LogicalNot":
        v, p = parameter_value(obj(expr.get("operand")), owner, resolve, inv, budget, depth+1, seen)
        value, proof = 1-v, {"op": op, "operand": p}
    elif k == "BinaryOp" and op == "Equality":
        v, p = parameter_value(obj(expr.get("left")), owner, resolve, inv, budget, depth+1, seen)
        lit = signed_literal(obj(expr.get("right")))
        value, proof = int(v == lit), {"op": op, "operand": p, "literal": lit}
    elif k == "BinaryOp" and op in ("BinaryAnd", "LogicalAnd"):
        l, r = obj(expr.get("left")), obj(expr.get("right"))
        require(all(x.get("kind") == "BinaryOp" and x.get("op") == "Equality"
                    for x in (l, r)), "unsupported_parameter_condition_children")
        a, ap = parameter_test(l, owner, resolve, inv, budget, depth+1, seen)
        b, bp = parameter_test(r, owner, resolve, inv, budget, depth+1, seen)
        value, proof = a & b, {"op": op, "args": [ap, bp]}
    else:
        raise Unsupported("unsupported_parameter_condition")
    tag(expr, value)
    return value, {**proof, "value": value}


def fixed_endpoint(expr, resolve, raw, declared):
    require(expr.get("kind") in LEAVES, "unsupported_runtime_endpoint")
    base, chain = decompose(expr)
    require(all("constant" not in n for n in (base, *chain)),
            "unexpected_runtime_constant_tag")
    for sel in chain:
        keys = ("selector",) if sel["kind"] == "ElementSelect" else ("left", "right")
        require(all(obj(sel.get(k)).get("kind") == "IntegerLiteral" for k in keys),
                "nonliteral_selection")
    ep = endpoint(expr, resolve, raw, declared, {})
    require(not ep["outer_packed_indices"], "packed_outer_coordinate_outside_scope")
    return ep


def runtime_tree(expr, resolve, raw, declared, dst):
    leaves = []
    seen = coordinate_set(dst)
    budget = [MAX_NODES]

    def leaf(e, n):
        require(result_shape(e) == ("logic", n), "runtime_operand_shape_disagreement")
        ep = fixed_endpoint(e, resolve, raw, declared)
        coords = coordinate_set(ep)
        require(not seen & coords, "repeated_or_target_alias_coordinate")
        seen.update(coords)
        i = len(leaves)
        leaves.append(ep)
        return {"leaf": i}

    def walk(e, depth=0):
        tick(budget, depth)
        require(isinstance(e, dict) and e.get("type") == "logic"
                and "constant" not in e, "unsupported_scalar_runtime_expression")
        k, op = e.get("kind"), e.get("op")
        if k in LEAVES:
            return leaf(e, 1)
        if k == "UnaryOp" and op in ("LogicalNot", "BitwiseNot"):
            return {"op": op, "args": [walk(e.get("operand"), depth+1)]}
        if k == "BinaryOp" and op in AND_OR:
            return {"op": op, "args": [walk(e.get("left"), depth+1), walk(e.get("right"), depth+1)]}
        if k == "BinaryOp" and op == "Equality":
            left, right = obj(e.get("left")), obj(e.get("right"))
            state, n = result_shape(left)
            require(state == "logic" and 1 <= n <= 32
                    and result_shape(right) == (state, n),
                    "comparison_operand_shape_disagreement")
            args = []
            for x in (left, right):
                tick(budget, depth+1)
                if x.get("kind") in LEAVES:
                    args.append(leaf(x, n))
                else:
                    require(n == 1 and x.get("kind") == "Conversion"
                            and obj(x.get("operand")).get("kind") == "IntegerLiteral"
                            and obj(x.get("operand")).get("type") == "bit[0:0]",
                            "unsupported_scalar_comparison_constant")
                    args.append({"constant": constant_operand(x, state, n, {})})
            require(any("leaf" in a for a in args), "comparison_requires_runtime_operand")
            return {"op": op, "width": n, "args": args}
        raise Unsupported("unsupported_scalar_runtime_operator")
    tree = walk(expr)
    require(bool(leaves), "no_runtime_coordinates")
    return tree, leaves


def family(node):
    lhs, rhs = obj(node.get("left")), obj(node.get("right"))
    if lhs.get("type") != "logic" or rhs.get("type") != "logic":
        return None
    if rhs.get("kind") == "ConditionalOp":
        cs = rhs.get("conditions")
        if not isinstance(cs, list) or len(cs) != 1:
            return None
        c = obj(obj(cs[0]).get("expr"))
        if (c.get("type") == PARAM_TYPE or
                c.get("op") == "LogicalNot" and obj(c.get("operand")).get("type") == PARAM_TYPE or
                c.get("op") in ("BinaryAnd", "LogicalAnd") and
                obj(obj(c.get("left")).get("left")).get("type") == PARAM_TYPE):
            if any(obj(rhs.get(k)).get("kind") == "Conversion" for k in ("left", "right")):
                return "parameter_scalar_mux"
    if rhs.get("kind") == "BinaryOp" and rhs.get("op") == "BinaryAnd":
        syn = syntax(rhs)
        if not syn["scan_complete"]:
            raise ValueError("incomplete_scalar_control_syntax")
        if "BinaryOp:Equality" in syn["operators"]:
            return "logical_comparison"
    return None


def expand(node, context, owner, resolve, raw, declared, inv):
    require(context in ("continuous", "AlwaysComb") and node.get("kind") == "Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None and node.get("type") == "logic",
            "unsupported_scalar_control_assignment")
    f = family(node)
    require(f is not None, "unsupported_scalar_control_shape")
    lhs, rhs = node["left"], node["right"]
    local = lambda e: resolve(owner, e)
    dst = fixed_endpoint(lhs, local, raw, declared)
    require(len(dst["bits_lsb_first"]) == 1, "not_scalar_target_coordinate")
    proof = None
    active = True
    if f == "parameter_scalar_mux":
        value, proof = parameter_test(condition_expr(rhs), owner, resolve, inv, [MAX_NODES])
        branches = [obj(rhs.get("left")), obj(rhs.get("right"))]
        zeros = [i for i, x in enumerate(branches) if x.get("kind") == "Conversion"]
        require(len(zeros) == 1, "unsupported_zero_branch")
        zi = zeros[0]
        zero = branches[zi]
        require(zero.get("type") == "logic"
                and obj(zero.get("operand")).get("kind") == "IntegerLiteral"
                and obj(zero.get("operand")).get("type") == "bit[0:0]"
                and literal_width(zero["operand"]) == 1
                and evaluate(zero, {}) == 0, "unproven_typed_zero_branch")
        active = (0 if value else 1) != zi
        if active:
            require("constant" not in rhs, "unexpected_runtime_constant_tag")
        else:
            tag(rhs, 0)
        expr = branches[1-zi]
    else:
        expr = rhs
    tree, operands = runtime_tree(expr, local, raw, declared, dst)
    pairs = [{"source": ep["signal"], "source_bit": b,
              "target": dst["signal"], "target_bit": dst["bits_lsb_first"][0]}
             for ep in operands for b in ep["bits_lsb_first"]]
    return {"family": f, "target": dst, "operands": operands, "tree": tree,
            "parameter_proof": proof, "runtime_branch_active": active,
            "pairs": pairs if active else [],
            "inactive_alternative_pairs": [] if active else pairs,
            "local_values": [] if active else [
                {"target": dst["signal"], "target_bit": dst["bits_lsb_first"][0], "value": 0}],
            "potential_pairs": len(pairs) if active else 0,
            "model_domain": "defined_binary_inputs_only", "permanent_constant": "not_inferred",
            "functional_influence": "not_proven", "guard_feasibility": "not_proven",
            "priority": "not_proven", "timing": "not_proven"}


def audit_scalar_control(ast, index, graph, *, _prepared=None):
    p = _Preparation(ast, index, graph) if _prepared is None else _prepared
    census, residual, replay, cap, resolver, raw, declared, inv, flat, edges = p.common(ast, index, graph)
    rows = []
    count = 0
    for occ in census["items"]:
        node = at_pointer(ast, occ["ast_path"])
        f = family(node)
        if f is None:
            continue
        if len(rows) >= MAX_ROWS:
            raise ValueError("scalar_control_row_budget")
        row = {k: occ[k] for k in ("ast_path", "instance", "context", "source",
                                     "historical_status", "flat_assignment_id")}
        i = row["flat_assignment_id"]
        row.update(family=f, coverage="partial", historical_residual=i in residual)
        try:
            require(i is not None and i in cap, "missing_exact_capture")
            original, owner, partial = cap[i]
            require(original is node and owner == row["instance"], "capture_identity_disagreement")
            require(not partial, "unsupported_procedural_context")
            candidate = expand(node, row["context"], owner, resolver.resolve_exact, raw, declared, inv)
            dst = candidate["target"]
            selection = ({"kind": "bit", "index": dst["bits_lsb_first"][0]}
                         if node["left"]["kind"] == "ElementSelect" else {"kind": "whole"})
            h = flat["items"][i]
            require(node["left"]["kind"] in ("NamedValue", "ElementSelect")
                    and h["target"] == dst["signal"]
                    and replay["items"][i]["target_selection"] == selection,
                    "historical_target_selection_disagreement")
            require(h["coverage"] == "partial" and h["edge_count"] == 0
                    and not edges[i] and h["constant_target_bits"] == [],
                    "historical_position_evidence_outside_scope")
        except Unsupported as exc:
            row["reason"] = str(exc)
        else:
            count += sum(len(candidate[k]) for k in ("pairs", "inactive_alternative_pairs", "local_values"))
            if count > MAX_COORDINATES:
                raise ValueError("scalar_control_coordinate_budget")
            row.update(coverage="scalar_control_candidates", candidate=candidate)
        rows.append(row)
    good = [r for r in rows if "candidate" in r]
    return {"schema_version": 1, "scope": "bounded_scalar_control_composition",
            "counts": {"roots": len(rows), "supported": len(good), "partial": len(rows)-len(good),
                       "supported_residual": sum(r["historical_residual"] for r in good),
                       "supported_by_family": dict(Counter(r["family"] for r in good)),
                       "potential_pairs": sum(r["candidate"]["potential_pairs"] for r in good),
                       "local_value_records": sum(len(r["candidate"]["local_values"]) for r in good),
                       "inactive_alternative_pairs": sum(len(r["candidate"]["inactive_alternative_pairs"]) for r in good),
                       "stored_coordinates": count, "truncated": False},
            "items": rows, "partial_reasons": dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact": True, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured",
            "functional_influence": "not_proven"}
