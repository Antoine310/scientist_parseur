"""Local coordinates for direct signedness casts of fixed packed selections."""

from collections import Counter

from .addition_candidates import endpoint as selected_endpoint
from .array_dependencies import Unsupported, layouts
from .bit_widths import width
from .capture_omissions import at, audit_omissions
from .dynamic_conversion_candidates import endpoint, position_map, require, shape
from .procedural_bit_copy_candidates import control_path
from .selection_composition_candidates import kind, runtime
from .symbols import SignalResolver
from .typed_layout import raw_layouts


SIGNEDNESS = {"$signed": True, "$unsigned": False}
MAX_COORDINATES = 32768


def expand(ast, receipt, resolve, raw, declared):
    path = receipt["ast_path"]
    assignment = at(ast, path)
    lhs, rhs = assignment["left"], assignment["right"]
    context = receipt["context"]
    require(context in ("continuous", "AlwaysComb") and kind(lhs) == "NamedValue"
            and assignment.get("type") == lhs.get("type") == rhs.get("type")
            and assignment.get("isNonBlocking") is False
            and assignment.get("op") is None and assignment.get("timingControl") is None,
            "unsupported_assignment")
    runtime(lhs, rhs)
    target = endpoint(lhs, resolve, raw)
    conversions = []
    expr = rhs
    pointer = "/right"
    while kind(expr) == "Conversion":
        require(len(conversions) < 2 and expr.get("isImplicit", True) is True,
                "unsupported_conversion_chain")
        runtime(expr)
        conversions.append((expr, pointer))
        expr = expr.get("operand")
        pointer += "/operand"
    require(conversions and kind(expr) == "Call", "not_direct_signedness_call")
    callee = expr.get("subroutine")
    require(isinstance(callee, str) and callee in SIGNEDNESS, "not_builtin_signedness_call")
    arguments = expr.get("arguments")
    require(isinstance(arguments, list) and len(arguments) == 1
            and kind(arguments[0]) in ("ElementSelect", "RangeSelect"),
            "not_direct_selected_argument")
    value = arguments[0]
    require(kind(value.get("value")) == "NamedValue", "unsupported_selection_base")
    runtime(expr, value, value.get("value"))
    selection_path = pointer + "/arguments/0"
    selections = receipt["selection_receipts"]
    require(len(selections) == 1 and selections[0]["path"] == selection_path
            and selections[0]["inside_call_arguments"] is True, "selection_receipt_disagreement")
    source = selected_endpoint(value, resolve, raw, declared)
    require(source["signal"] != target["signal"] and len(source["outer_packed_indices"]) <= 1,
            "unsupported_endpoint_layout")

    arg_shape, current = shape(value), shape(expr)
    require(arg_shape[3] == current[3] and width(arg_shape) == width(current)
            and current[2] == SIGNEDNESS[callee], "signedness_call_type_disagreement")
    positions = list(source["bits_lsb_first"])
    stages = []
    for node, conversion_path in reversed(conversions):
        destination = shape(node)
        mode, mapping = position_map(current, destination)
        positions = [positions[p] if p is not None else None for p in mapping]
        stages.append({"ast_path": path + conversion_path, "mode": mode,
                       "destination_type": node["type"]})
        current = destination
    require(len(positions) == len(target["bits_lsb_first"]), "target_width_disagreement")
    if context == "AlwaysComb":
        controls = control_path(ast, path, require_inside=False)
    else:
        parent, _, field = path.rpartition("/")
        require(field == "assignment" and kind(at(ast, parent)) == "ContinuousAssign",
                "unproven_continuous_assignment")
        controls = {"continuous_assign_ast_path": parent}

    return {
        "operation": callee,
        "call_ast_path": path + pointer,
        "selection_ast_path": path + selection_path,
        "target_ast_path": path + "/left",
        "source": source, "target": target,
        "conversion_stages": stages,
        "pairs": [{"target_bit": dst, "source_bit": src}
                  for dst, src in zip(target["bits_lsb_first"], positions) if src is not None],
        "zero_fill_bits": [dst for dst, src in zip(target["bits_lsb_first"], positions) if src is None],
        "control_path": controls,
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven",
        "functional_influence": "not_proven",
        "permanent_constant": "not_inferred",
    }


def audit_omitted_selected_casts(ast, index, graph):
    omissions, _ = audit_omissions(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    items = []
    counts = Counter(candidates=0, refused=0, pairs=0, local_zero_bits=0)
    for receipt in omissions["items"]:
        if receipt["family"] != "call_argument":
            continue
        row = dict(receipt)
        items.append(row)
        owner = receipt["instance"]
        try:
            require(isinstance(owner, str), "unproven_instance")
            candidate = expand(ast, receipt, lambda leaf: resolver.resolve_exact(owner, leaf), raw, declared)
        except Unsupported as exc:
            row["reason"] = str(exc)
            counts["refused"] += 1
            continue
        row["candidate"] = candidate
        counts["candidates"] += 1
        counts["pairs"] += len(candidate["pairs"])
        counts["local_zero_bits"] += len(candidate["zero_fill_bits"])
        require(counts["pairs"] + counts["local_zero_bits"] <= MAX_COORDINATES, "cast_coordinate_budget")
    return {
        "schema_version": 1,
        "scope": "pr146_omitted_call_statement_local_selected_cast",
        "items": items,
        "counts": dict(counts, sites=len(items)),
        "historical_graph_promoted": False,
        "new_historical_edges": 0,
    }, omissions
