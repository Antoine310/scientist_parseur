"""Local binary enum muxes with a scalar Boolean guard expression."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import MAX_COORDINATES, require
from .enum_conversion_candidates import enum_table
from .non_selection_binary_gate_candidates import TABLES
from .non_selection_enum_transfer_candidates import MAX_TRANSFER_WIDTH
from .non_selection_scalar_tree_candidates import MAX_NODES, UNARY, binary_tree_model, tree
from .omitted_enum_mux_candidates import LOCAL_ENUM, branch, enum_result
from .symbols import SignalResolver
from .typed_layout import TOKEN, Types, raw_layouts


def guard_expr(node):
    lhs, rhs = node["left"], node["right"]
    typ = lhs.get("type")
    if (lhs.get("kind") != "NamedValue" or rhs.get("kind") != "ConditionalOp" or not isinstance(typ, str)
            or not (TOKEN.fullmatch(typ) or LOCAL_ENUM.fullmatch(typ))
            or any(rhs.get(side, {}).get("kind") != "NamedValue" for side in ("left", "right"))):
        return None
    conditions = rhs.get("conditions")
    if isinstance(conditions, list) and len(conditions) == 1 and set(conditions[0]) == {"expr"}:
        guard = conditions[0]["expr"]
        if isinstance(guard, dict) and guard.get("op") in TABLES.keys() | UNARY:
            return guard
    return None


def audit_enum_guards(ast, index, remaining):
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "composed_enum_guard_type_budget")
    items, refused = [], Counter()
    valuations = 0
    for row in remaining:
        owner, path = row["instance"], row["ast_path"]
        node = at(ast, path)
        guard = guard_expr(node)
        if guard is None:
            continue
        try:
            tree(guard, [MAX_NODES])
        except Unsupported as exc:
            if str(exc) != "scalar_tree_node_budget":
                continue
        receipt = dict(row)
        items.append(receipt)
        lhs, rhs = node["left"], node["right"]

        def resolve(expr):
            return resolver.resolve_exact(owner, expr)

        try:
            require(row["context"] in ("continuous", "AlwaysComb") and node.get("isNonBlocking") is False,
                    "unsupported_composed_enum_guard_context")
            require(node.get("kind") == "Assignment" and node.get("type") == lhs.get("type")
                    and node.get("op") is None and node.get("timingControl") is None and "constant" not in rhs,
                    "unsupported_composed_enum_guard_assignment")
            target = resolve(lhs)
            require(target is not None and raw.get(target) == lhs["type"] and "constant" not in lhs,
                    "unproven_composed_enum_guard_target")
            name, definition, declaration_path = enum_result(ast, path, lhs["type"], rhs.get("type"), types)
            base = definition.get("baseType")
            layout = {**definition, "baseType": "logic[0:0]"} if base == "logic" else definition
            _, width, table = enum_table(layout, max_width=MAX_TRANSFER_WIDTH)
            model = binary_tree_model(guard, resolve, raw, target=target)
            choices = {}
            for side, label in (("left", "when_true"), ("right", "when_false")):
                expr = rhs[side]
                _, decl, _ = enum_result(ast, path, lhs["type"], expr.get("type"), types)
                require(decl is definition, "composed_enum_arm_identity_disagreement")
                member = branch(expr, expr["type"], resolve, table, width)
                addr, _ = expr["symbol"].split(" ", 1)
                ordinal = next(i for i, current in enumerate(definition["members"]) if str(current["addr"]) == addr)
                choices[label] = {**member, "enum_member_ast_path": f"{declaration_path}/members/{ordinal}"}
        except Unsupported as exc:
            receipt["reason"] = str(exc)
            refused[str(exc)] += 1
            continue
        number = [choices["when_true" if bit == "1" else "when_false"]["value"]
                  for bit in model["output_by_input_mask"]]
        receipt["candidate"] = {
            "target": {"signal": target, "bits_lsb_first": list(range(width))},
            "enum_type": name, "base_type": base, "enum_declaration_ast_path": declaration_path,
            "condition_rhs_path": "/conditions/0/expr", "guard": model, **choices,
            "result_by_input_mask": number, "model_domain": "defined_binary_inputs_only",
            "observation": "rhs_at_assignment_evaluation_not_final_target",
            "guard_feasibility": "not_proven", "functional_influence": "not_proven",
        }
        valuations += len(number)
        require(valuations <= MAX_COORDINATES, "composed_enum_guard_valuation_budget")
    return {"schema_version": 1, "scope": "non_selection_enum_mux_composed_binary_guards",
            "items": items, "counts": {"sites": len(items), "admitted": len(items) - sum(refused.values()),
                                       "refused": sum(refused.values()), "valuations": valuations,
                                       "refusals_by_reason": dict(refused)}, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
