"""Amount-indexed coordinates for a signed fixed slice, shift, and truncation."""

from .addition_candidates import endpoint as selected_endpoint
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at, audit_omissions
from .dynamic_conversion_candidates import endpoint, position_map, require, shape
from .procedural_bit_copy_candidates import control_path
from .selection_composition_candidates import kind, obj, runtime
from .symbols import SignalResolver
from .typed_layout import raw_layouts


MAX_AMOUNT_BITS = 4
MAX_MAPPED_POSITIONS = 32768


def expand(ast, receipt, resolve, raw, declared):
    path = receipt["ast_path"]
    assignment = at(ast, path)
    lhs, rhs = assignment["left"], assignment["right"]
    require(kind(lhs) == "NamedValue" and kind(rhs) == "Conversion"
            and assignment.get("type") == lhs.get("type") == rhs.get("type")
            and assignment.get("isNonBlocking") is False
            and assignment.get("op") is None and assignment.get("timingControl") is None
            and rhs.get("isImplicit", True) is True, "unsupported_assignment")
    op = rhs.get("operand")
    require(kind(op) == "BinaryOp" and op.get("op") == "ArithmeticShiftRight",
            "not_arithmetic_shift")
    call, amount = op.get("left"), op.get("right")
    require(kind(call) == "Call" and call.get("subroutine") == "$signed"
            and op.get("type") == call.get("type"), "not_builtin_signed_shift")
    args = call.get("arguments")
    require(isinstance(args, list) and len(args) == 1 and kind(args[0]) == "RangeSelect"
            and kind(args[0].get("value")) == "NamedValue", "not_direct_selected_argument")
    value = args[0]
    selection_path = "/right/operand/left/arguments/0"
    receipts = receipt["selection_receipts"]
    require(len(receipts) == 1 and receipts[0]["path"] == selection_path
            and receipts[0]["inside_call_arguments"] is True, "selection_receipt_disagreement")
    runtime(lhs, rhs, op, call, amount, value, value.get("value"))
    src = selected_endpoint(value, resolve, raw, declared)
    amt = endpoint(amount, resolve, raw)
    dst = endpoint(lhs, resolve, raw)
    value_type, signed_type = shape(value), shape(call)
    amount_type, target_type = shape(amount), shape(lhs)
    require(signed_type[2] and width(value_type) == width(signed_type)
            and value_type[3] == signed_type[3] == target_type[3]
            and not amount_type[2] and 1 <= width(amount_type) <= MAX_AMOUNT_BITS,
            "unsupported_shift_type")
    require(not src["outer_packed_indices"]
            and len({src["signal"], amt["signal"], dst["signal"]}) == 3,
            "unsupported_endpoint_layout")
    mode, positions = position_map(signed_type, target_type)
    require(mode == "truncate_msb", "requires_explicit_low_result_truncation")
    n = len(src["bits_lsb_first"])
    choices = [{"amount": k, "source_bits_lsb_first": [src["bits_lsb_first"][min(i + k, n - 1)]
                                                       for i in positions]}
               for k in range(1 << width(amount_type))]
    if receipt["context"] == "AlwaysComb":
        controls = control_path(ast, path, require_inside=False)
    else:
        parent, _, field = path.rpartition("/")
        require(receipt["context"] == "continuous" and field == "assignment"
                and kind(at(ast, parent)) == "ContinuousAssign", "unproven_continuous_assignment")
        controls = {"continuous_assign_ast_path": parent}
    return {
        "operation": "arithmetic_shift_right_then_truncate",
        "source": src, "amount": amt, "target": dst, "choices": choices,
        "signed_intermediate_width": width(signed_type),
        "control_path": controls,
        "selection_ast_path": path + selection_path,
        "shift_ast_path": path + "/right/operand",
        "target_ast_path": path + "/left",
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven",
        "functional_influence": "not_proven",
    }


def audit_omitted_selected_shifts(ast, index, graph):
    omissions, _ = audit_omissions(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    items = []
    candidates = positions = 0
    for receipt in omissions["items"]:
        if receipt["family"] != "call_argument":
            continue
        assignment = at(ast, receipt["ast_path"])
        rhs = assignment["right"]
        if kind(rhs) != "Conversion" or obj(rhs.get("operand")).get("op") != "ArithmeticShiftRight":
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
        positions += sum(len(x["source_bits_lsb_first"]) for x in result["choices"])
        require(positions <= MAX_MAPPED_POSITIONS, "shift_coordinate_budget")
        row["candidate"] = result
    return {
        "schema_version": 1,
        "scope": "pr146_omitted_call_selected_arithmetic_shift_truncation",
        "items": items,
        "counts": {"sites": len(items), "candidates": candidates, "refused": len(items) - candidates,
                   "mapped_positions": positions},
        "historical_graph_promoted": False,
        "new_historical_edges": 0,
    }, omissions
