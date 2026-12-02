"""Local signed concatenation models for a mux and a bounded arithmetic shift."""

from .addition_candidates import endpoint as packed_endpoint
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at, audit_omissions
from .dynamic_conversion_candidates import endpoint, position_map, require, shape
from .selection_composition_candidates import kind, obj, runtime
from .symbols import SignalResolver
from .typed_layout import raw_layouts


MAX_AMOUNT_BITS = 5
MAX_MAPPED_POSITIONS = 32768


def word_bits(expr, path, resolve, raw, declared):
    runtime(expr)
    if kind(expr) == "BinaryOp":
        require(expr.get("op") == "BinaryAnd" and expr.get("type") == "logic",
                "unsupported_concat_bit_operator")
        inputs = []
        for side in ("left", "right"):
            operand = expr[side]
            runtime(operand)
            require(kind(operand) == "NamedValue" and operand.get("type") == "logic",
                    "unsupported_concat_and_operand")
            inputs.append(endpoint(operand, resolve, raw)["signal"])
        return [{"operator": "and", "signals": inputs, "bits": [0, 0], "ast_path": path}], []
    require(kind(expr) in ("NamedValue", "RangeSelect"), "unsupported_concat_operand")
    values = packed_endpoint(expr, resolve, raw, declared)
    require(not values["outer_packed_indices"], "unsupported_packed_concat_operand")
    selected = kind(expr) == "RangeSelect"
    if selected:
        require(kind(expr.get("value")) == "NamedValue", "unsupported_selection_base")
        runtime(expr["value"])
    return [{"operator": "bit", "signal": values["signal"], "bit": bit, "ast_path": path}
            for bit in values["bits_lsb_first"]], [path] if selected else []


def signed_word(expr, path, result_type, resolve, raw, declared):
    runtime(expr)
    require(expr.get("type") == result_type, "signed_word_result_type_disagreement")
    if kind(expr) == "Conversion":
        require(expr.get("isImplicit", True) is True, "unsupported_explicit_conversion")
        call, call_path = expr.get("operand"), path + "/operand"
    else:
        call, call_path = expr, path
    require(kind(call) == "Call" and call.get("subroutine") == "$signed", "not_builtin_signed_call")
    args = call.get("arguments")
    require(isinstance(args, list) and len(args) == 1, "unsupported_signed_call_arity")
    arg, arg_path = args[0], call_path + "/arguments/0"
    runtime(call, arg)
    arg_type, call_type = shape(arg), shape(call)
    require(call_type[2] and arg_type[3] == call_type[3] and width(arg_type) == width(call_type),
            "signed_call_type_disagreement")
    if kind(arg) == "Concatenation":
        require(not arg_type[2] and isinstance(arg.get("operands"), list)
                and 2 <= len(arg["operands"]) <= 3, "unsupported_signed_concat")
        bits, selections = [], [arg_path]
        for i in reversed(range(len(arg["operands"]))):
            part = arg["operands"][i]
            part_bits, part_selects = word_bits(part, f"{arg_path}/operands/{i}", resolve, raw, declared)
            require(shape(part)[3] == arg_type[3], "concat_operand_state_disagreement")
            bits.extend(part_bits)
            selections.extend(part_selects)
        require(len(bits) == width(arg_type), "concatenation_width_disagreement")
    else:
        bits, selections = word_bits(arg, arg_path, resolve, raw, declared)
    mode, positions = position_map(call_type, shape(expr))
    require(mode in ("same_width", "sign_extend") and len(bits) == width(call_type),
            "unsupported_signed_word_resize")
    return [bits[i] for i in positions], selections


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
    op = rhs["operand"]
    runtime(lhs, rhs, op)
    target = endpoint(lhs, resolve, raw)
    result = shape(op)
    require(result[2] and position_map(result, shape(lhs))[0] == "same_width",
            "unproven_signed_result")
    op_path = path + "/right/operand"
    if kind(op) == "ConditionalOp":
        conditions = op.get("conditions")
        require(isinstance(conditions, list) and len(conditions) == 1
                and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"},
                "requires_single_plain_condition")
        guard = conditions[0]["expr"]
        runtime(guard)
        require(guard.get("type") == "logic", "unsupported_guard")
        control = endpoint(guard, resolve, raw)
        left, ls = signed_word(op.get("left"), op_path + "/left", op["type"], resolve, raw, declared)
        right, rs = signed_word(op.get("right"), op_path + "/right", op["type"], resolve, raw, declared)
        selections = ls + rs
        model = {"operation": "signed_mux", "control": control, "false_bits": right, "true_bits": left}
        mapped = len(left) + len(right)
    else:
        require(kind(op) == "BinaryOp" and op.get("op") == "ArithmeticShiftRight",
                "not_arithmetic_shift")
        amount = op.get("right")
        runtime(amount)
        control = endpoint(amount, resolve, raw)
        require(not shape(amount)[2] and width(shape(amount)) <= MAX_AMOUNT_BITS,
                "unsupported_shift_amount")
        bits, selections = signed_word(op.get("left"), op_path + "/left", op["type"], resolve, raw, declared)
        choice_count = 1 << len(control["bits_lsb_first"])
        choices = [{"amount": k, "ordinals": [min(i + k, len(bits) - 1) for i in range(len(bits))]}
                   for k in range(choice_count)]
        model = {"operation": "arithmetic_shift_right", "control": control, "source_bits": bits, "choices": choices}
        mapped = len(bits) * len(choices)
    expected = {path + r["path"] for r in receipt["selection_receipts"] if r["inside_call_arguments"]}
    require(bool(expected) and set(selections) == expected, "concat_receipt_disagreement")
    return dict(model, target=target, selection_ast_paths=selections, expression_ast_path=op_path,
                mapped_positions=mapped, model_domain="defined_binary_inputs_only",
                observation="rhs_at_assignment_evaluation_not_final_target", functional_influence="not_proven")


def audit_omitted_signed_concats(ast, index, graph):
    omissions, _ = audit_omissions(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    items = []
    candidates = positions = 0
    for receipt in omissions["items"]:
        if receipt["family"] != "call_argument":
            continue
        if not any(r["kind"] == "Concatenation" and r["inside_call_arguments"]
                   for r in receipt["selection_receipts"]):
            continue
        rhs = at(ast, receipt["ast_path"])["right"]
        operand = obj(rhs.get("operand"))
        if operand.get("kind") != "ConditionalOp" and operand.get("op") != "ArithmeticShiftRight":
            continue
        row = dict(receipt)
        items.append(row)
        try:
            owner = receipt["instance"]
            require(isinstance(owner, str), "unproven_instance")
            candidate = expand(ast, receipt, lambda leaf: resolver.resolve_exact(owner, leaf), raw, declared)
        except Unsupported as exc:
            row["reason"] = str(exc)
            continue
        candidates += 1
        positions += candidate["mapped_positions"]
        require(positions <= MAX_MAPPED_POSITIONS, "concat_coordinate_budget")
        row["candidate"] = candidate
    return {"schema_version": 1, "scope": "pr146_omitted_call_signed_concat_composition",
            "items": items, "counts": {"sites": len(items), "candidates": candidates,
                                      "refused": len(items) - candidates, "mapped_positions": positions},
            "historical_graph_promoted": False, "new_historical_edges": 0}, omissions
