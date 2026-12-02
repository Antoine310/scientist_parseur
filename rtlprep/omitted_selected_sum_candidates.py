"""Local modular sums of signed casts with exact packed operand coordinates."""

from .addition_candidates import endpoint as packed_endpoint
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at, audit_omissions
from .dynamic_conversion_candidates import endpoint, position_map, require, shape
from .selection_composition_candidates import kind, obj, runtime
from .symbols import SignalResolver
from .typed_layout import raw_layouts


MAX_TERMS = 8
MAX_MAPPED_POSITIONS = 32768


def term(expr, path, result_type, resolve, raw, declared):
    runtime(expr)
    if kind(expr) == "Conversion":
        call = expr.get("operand")
        call_path = path + "/operand"
        require(expr.get("type") == result_type and expr.get("isImplicit", True) is True,
                "unsupported_term_conversion")
    else:
        call, call_path = expr, path
        require(expr.get("type") == result_type, "term_width_requires_conversion")
    require(kind(call) == "Call" and call.get("subroutine") == "$signed", "not_builtin_signed_term")
    args = call.get("arguments")
    require(isinstance(args, list) and len(args) == 1
            and kind(args[0]) in ("NamedValue", "RangeSelect", "ElementSelect"),
            "unsupported_term_argument")
    arg = args[0]
    runtime(call, arg)
    argument_type, call_type = shape(arg), shape(call)
    require(call_type[2] and width(argument_type) == width(call_type)
            and argument_type[3] == call_type[3], "signed_term_type_disagreement")
    source = packed_endpoint(arg, resolve, raw, declared)
    require(len(source["outer_packed_indices"]) <= 1, "unsupported_packed_term")
    selections = []
    selection, selection_path = arg, call_path + "/arguments/0"
    while kind(selection) in ("ElementSelect", "RangeSelect"):
        selections.append(selection_path)
        selection, selection_path = selection["value"], selection_path + "/value"
        runtime(selection)
    mode, positions = position_map(call_type, shape(expr))
    require(mode in ("same_width", "sign_extend"), "unsupported_signed_term_conversion")
    return {
        "call_ast_path": call_path,
        "argument_ast_path": call_path + "/arguments/0",
        "selection_ast_paths": selections,
        "source": source, "width": width(argument_type), "conversion": mode,
        "source_bits_lsb_first": [source["bits_lsb_first"][i] for i in positions],
    }


def expand(ast, receipt, resolve, raw, declared):
    path = receipt["ast_path"]
    assignment = at(ast, path)
    lhs, rhs = assignment["left"], assignment["right"]
    parent, _, field = path.rpartition("/")
    require(receipt["context"] == "continuous" and field == "assignment"
            and kind(at(ast, parent)) == "ContinuousAssign" and kind(lhs) == "NamedValue"
            and kind(rhs) == "Conversion" and assignment.get("type") == lhs.get("type") == rhs.get("type")
            and assignment.get("isNonBlocking") is False
            and assignment.get("op") is None and assignment.get("timingControl") is None
            and rhs.get("isImplicit", True) is True, "unsupported_assignment")
    root = rhs.get("operand")
    require(kind(root) == "BinaryOp" and root.get("op") == "Add", "not_signed_sum")
    runtime(lhs, rhs, root)
    dst = endpoint(lhs, resolve, raw)
    result = shape(root)
    require(result[2] and position_map(result, shape(lhs))[0] == "same_width",
            "unproven_modular_result")
    result_type = root["type"]
    terms = []
    stack = [(root, path + "/right/operand")]
    while stack:
        expr, expr_path = stack.pop()
        require(len(terms) + len(stack) < MAX_TERMS, "sum_term_budget")
        if kind(expr) == "BinaryOp":
            runtime(expr)
            require(expr.get("op") == "Add" and expr.get("type") == result_type,
                    "unsupported_sum_node")
            stack.extend(((expr.get("right"), expr_path + "/right"),
                          (expr.get("left"), expr_path + "/left")))
        else:
            terms.append(term(expr, expr_path, result_type, resolve, raw, declared))
    expected = {path + r["path"] for r in receipt["selection_receipts"] if r["inside_call_arguments"]}
    represented = {p for t in terms for p in t["selection_ast_paths"]}
    require(bool(expected) and represented == expected, "sum_selection_receipt_disagreement")
    return {
        "operator": "modular_addition",
        "modulus": 1 << width(result),
        "width": width(result), "target": dst, "terms": terms,
        "target_ast_path": path + "/left",
        "continuous_assign_ast_path": parent,
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "functional_influence": "not_proven",
    }


def audit_omitted_selected_sums(ast, index, graph):
    omissions, _ = audit_omissions(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    items = []
    candidates = positions = 0
    for receipt in omissions["items"]:
        if receipt["family"] != "call_argument":
            continue
        rhs = at(ast, receipt["ast_path"])["right"]
        if kind(rhs) != "Conversion" or obj(rhs.get("operand")).get("op") != "Add":
            continue
        row = dict(receipt)
        items.append(row)
        try:
            owner = receipt["instance"]
            require(isinstance(owner, str), "unproven_instance")
            result = expand(ast, receipt, lambda leaf: resolver.resolve_exact(owner, leaf), raw, declared)
        except Unsupported as exc:
            row["reason"] = str(exc)
            continue
        candidates += 1
        positions += sum(len(t["source_bits_lsb_first"]) for t in result["terms"])
        require(positions <= MAX_MAPPED_POSITIONS, "sum_coordinate_budget")
        row["candidate"] = result
    return {"schema_version": 1, "scope": "pr146_omitted_call_selected_modular_sum",
            "items": items, "counts": {"sites": len(items), "candidates": candidates,
                                      "refused": len(items) - candidates, "mapped_positions": positions},
            "historical_graph_promoted": False, "new_historical_edges": 0}, omissions
