"""Binary local equality on resolved words, package constants and enum encodings."""
from collections import Counter

from .arithmetic_range_candidates import package_bounds
from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, endpoint, require
from .enum_conversion_candidates import MAX_ENUM_WIDTH, enum_table
from .enum_member_writes import SYMBOL
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_literal_candidates import BIT_VECTOR, LOGIC_VALUE, decode
from .omitted_enum_mux_candidates import branch, enum_result
from .parameter_mux_candidates import inventory
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts

OPERATORS = {"Equality", "Inequality"}


def in_scope(expr):
    return (expr.get("kind") == "BinaryOp" and expr.get("op") in OPERATORS
            and all(isinstance(expr.get(k), dict) and (expr[k].get("kind") == "NamedValue" or literal_leaf(expr[k]))
                    for k in ("left", "right")))


def package_operand(expr, width, params, locals_):
    match = SYMBOL.fullmatch(expr.get("symbol", ""))
    require(match is not None, "malformed_comparison_symbol")
    addr, name = match.groups()
    package, decl = params.get(addr, (None, {}))
    require(addr not in locals_ and package is not None and decl.get("name") == name
            and decl.get("kind") == "Parameter" and decl.get("isLocal") is True
            and decl.get("isPort") is False and decl.get("isBody") is True
            and decl.get("type") == expr.get("type"), "unproven_comparison_package_constant")
    init = decl.get("initializer")
    require(isinstance(init, dict) and init.get("kind") == "Conversion" and init.get("type") == expr["type"],
            "unsupported_comparison_package_initializer")
    leaf = init.get("operand")
    require(isinstance(leaf, dict) and leaf.get("kind") == "IntegerLiteral"
            and BIT_VECTOR.fullmatch(leaf.get("type", "")) is not None
            and leaf["type"] == f"bit[{width - 1}:0]", "unsupported_comparison_package_initializer")
    bits = decode(leaf.get("value"), width, "bit")
    for term, tag, domain in ((leaf, "constant", "bit"), (init, "constant", "logic"),
                              (decl, "value", "logic"), (expr, "constant", "logic")):
        if tag in term or tag == "value":
            require(decode(term.get(tag), width, domain) == bits, "comparison_package_value_disagreement")
    return {"package": package, "parameter": name, "constant": int("".join(reversed(bits)), 2),
            "bits_lsb_first": [int(v) for v in bits]}


def comparison(ast, path, expr, resolve, raw, types, params, locals_, *, max_enum_width=MAX_ENUM_WIDTH):
    """Normalize one binary comparison at its precise AST site."""
    require(in_scope(expr) and expr.get("type") == "logic" and "constant" not in expr,
            "unsupported_comparison_expression")
    left, right = expr["left"], expr["right"]
    shape = LOGIC_VALUE.fullmatch(left.get("type", ""))
    if shape is not None:
        require(left["type"] == right.get("type"), "comparison_operand_type_disagreement")
        width = int(shape[1] or 0) + 1
        require(width <= 64, "comparison_width_budget")

        def operand(e):
            if literal_leaf(e):
                return constant_value(e, width)
            if resolve(e) is not None:
                return endpoint(e, resolve, raw)
            return package_operand(e, width, params, locals_)
    else:
        require(left.get("kind") == right.get("kind") == "NamedValue", "unsupported_enum_comparison_operands")
        enum_name, definition, declaration_path = enum_result(ast, path, left.get("type"), right.get("type"), types)
        base = definition.get("baseType")
        if base == "logic":
            # The existing table verifies the same one-bit codes for a
            # scalar implicit enum as for a packed [0:0] implicit enum.
            definition = {**definition, "baseType": "logic[0:0]"}
        _, width, table = enum_table(definition, max_width=max_enum_width)

        def operand(e):
            signal = resolve(e)
            if signal is not None:
                require(raw.get(signal) == e.get("type") and "constant" not in e, "unproven_enum_runtime_operand")
                return {"signal": signal, "enum_type": enum_name, "bits_lsb_first": list(range(width))}
            result = branch(e, e.get("type"), resolve, table, width)
            address, _ = e["symbol"].split(" ", 1)
            member = next(i for i, value in enumerate(definition["members"]) if str(value["addr"]) == address)
            return {**result, "constant": result["value"], "enum_type": enum_name,
                    "enum_member_ast_path": f"{declaration_path}/members/{member}",
                    "bits_lsb_first": [(result["value"] >> bit) & 1 for bit in range(width)]}
    a, b = operand(left), operand(right)
    signals = [v["signal"] for v in (a, b) if "signal" in v]
    require(bool(signals) and len(signals) == len(set(signals)), "comparison_requires_distinct_runtime_inputs")
    return {"operator": expr["op"], "width": width, "left": a, "right": b,
            "coordinates": [{"left_position": bit, "right_position": bit} for bit in range(width)],
            "reduction": "all_pairs_equal" if expr["op"] == "Equality" else "any_pair_differs",
            "model_domain": "defined_binary_inputs_only"}


def audit_equality(ast, index, remaining):
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    types, params = Types(ast), package_bounds(ast)
    _, locals_ = inventory(ast)
    require(not types.truncated, "comparison_type_budget")
    items, refusals = [], Counter()
    coordinate_count = 0
    for row in remaining:
        leaf = at(ast, row["non_conversion_ast_path"])
        if not in_scope(leaf):
            continue
        receipt = dict(row)
        items.append(receipt)
        owner, path = row["instance"], row["ast_path"]
        node = at(ast, path)
        nonblocking = node.get("isNonBlocking")
        resolve = lambda expr: resolver.resolve_exact(owner, expr)
        try:
            require((row["context"] in ("continuous", "AlwaysComb") and nonblocking is False)
                    or (row["context"] == "AlwaysFF" and nonblocking is True),
                    "unsupported_comparison_context")
            require(node.get("kind") == "Assignment" and node.get("op") is None
                    and node.get("timingControl") is None and node.get("type") == node["left"].get("type") == "logic"
                    and node["right"] is leaf, "unsupported_comparison_assignment")
            target = endpoint(node["left"], resolve, raw)
            model = comparison(ast, path, leaf, resolve, raw, types, params, locals_)
            require(target["signal"] not in (model["left"].get("signal"), model["right"].get("signal")),
                    "comparison_target_alias")
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refusals[str(exc)] += 1
            continue
        receipt["candidate"] = {**model, "target": target, "nonblocking": nonblocking,
                                "observation": "rhs_at_assignment_evaluation_not_final_target",
                                "guard_feasibility": "not_proven", "functional_influence": "not_proven"}
        coordinate_count += model["width"]
        require(coordinate_count <= MAX_COORDINATES, "non-selection comparison coordinate budget")
    return {"schema_version": 1, "scope": "non_selection_exact_binary_equality",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refusals.values()),
            "refused": sum(refusals.values()), "operand_coordinate_pairs": coordinate_count,
            "refusals_by_reason": dict(refusals)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
