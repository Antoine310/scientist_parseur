"""Local packed field maps for explicit structured assignment patterns."""

from .array_dependencies import Unsupported, layouts
from .capture_omissions import at, audit_omissions
from .csr_local_candidates import binary_enum
from .dynamic_conversion_candidates import require
from .localparam_range_concat_candidates import bound
from .packed_members import fields, observed_members, token
from .parameter_mux_candidates import inventory
from .procedural_bit_copy_candidates import control_path
from .selection_composition_candidates import kind, runtime
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .zero_extended_additions import endpoint


MAX_MAPPED_POSITIONS = 32768


def field_source(expr, typ, size, owner, resolver, raw, declared, params, types):
    cast = None
    has_enum_cast = typ != "logic"
    if has_enum_cast:
        require(size == 2 and kind(expr) == "Conversion" and expr.get("type") == typ,
                "unsupported_pattern_field_conversion")
        enum_type, members = binary_enum(typ, types, size)
        cast = {"enum_type": enum_type.split(" ", 1)[1],
                "encodings": [{"member": name, "value": value}
                              for name, value, _ in sorted(members.values(), key=lambda row: row[1])]}
        runtime(expr)
        expr = expr.get("operand")

    resolve = lambda leaf: resolver(owner, leaf)
    if has_enum_cast:
        require(kind(expr) == "RangeSelect" and expr.get("selectionKind") == "Simple",
                "requires_simple_enum_field_selection")
        selectors = ("left", "right")
    else:
        require(size == 1 and kind(expr) == "ElementSelect" and expr.get("type") == typ,
                "requires_scalar_field_selection")
        selectors = ("selector",)
    runtime(expr, expr.get("value"))
    require(kind(expr.get("value")) == "NamedValue" and expr["value"].get("type") == "logic[31:0]",
            "unsupported_pattern_source")
    constants, proofs = {}, []
    for key in selectors:
        addr, constant, proof = bound(expr[key], owner, resolver, params)
        constants[addr] = constant
        proofs.append(proof)
    result = endpoint(expr, resolve, raw, declared, constants)
    require(len(result["bits_lsb_first"]) == size and not result["outer_packed_indices"],
            "pattern_field_layout_disagreement")
    if has_enum_cast:
        hi, lo = (p["value"] for p in proofs)
        require(expr.get("type") == f"logic[{hi}:{lo}]" and result["bits_lsb_first"] == list(range(lo, hi + 1)),
                "enum_field_coordinate_disagreement")
    return result, proofs, cast


def expand(ast, receipt, resolver, raw, declared, params, types, seen_members):
    path = receipt["ast_path"]
    assignment = at(ast, path)
    lhs, rhs = assignment["left"], assignment["right"]
    require(receipt["context"] == "AlwaysComb" and kind(lhs) == "NamedValue"
            and kind(rhs) == "StructuredAssignmentPattern"
            and assignment.get("type") == lhs.get("type") == rhs.get("type")
            and assignment.get("isNonBlocking") is False
            and assignment.get("op") is None and assignment.get("timingControl") is None,
            "unsupported_pattern_assignment")
    runtime(lhs, rhs)
    owner = receipt["instance"]
    struct_type = lhs["type"]
    target = resolver(owner, lhs)
    require(target is not None and raw.get(target) == struct_type, "unproven_pattern_target")
    state, layout = fields(struct_type, types)
    require(state == "logic", "unsupported_pattern_state")
    setters = rhs.get("memberSetters")
    require(set(rhs) - {"kind", "type", "memberSetters"} <= {k for k in rhs if k.startswith("source_")}
            and isinstance(setters, list) and len(setters) == len(layout),
            "incomplete_or_implicit_pattern")
    by_field, by_addr = seen_members
    result = {}
    paths = []
    for i, setter in enumerate(setters):
        require(isinstance(setter, dict) and set(setter) == {"member", "expr"},
                "unsupported_pattern_setter")
        addr, name = token(setter)
        key = (struct_type, name)
        require(name in layout and name not in result and by_field.get(key) == {addr}
                and by_addr.get(addr) == {key}, "unproven_pattern_member_identity")
        typ, field_bits, offset = layout[name]
        source, proofs, enum = field_source(setter["expr"], typ, len(field_bits),
                                            owner, resolver, raw, declared, params, types)
        require(source["signal"] != target, "overlapping_pattern_endpoint_identity")
        setter_path = f"/right/memberSetters/{i}"
        selections_path = setter_path + ("/expr/operand" if enum is not None else "/expr")
        paths.append(selections_path)
        result[name] = {
            "setter_ast_path": path + setter_path,
            "selection_ast_path": path + selections_path,
            "field_bits_lsb_first": field_bits,
            "packed_target_bits_lsb_first": list(range(offset, offset + len(field_bits))),
            "source": source, "selector_proofs": proofs, "enum_cast": enum,
        }
    require(set(paths) == {r["path"] for r in receipt["selection_receipts"]},
            "pattern_selection_receipt_disagreement")
    return {"target": target, "packed_width": sum(len(x[1]) for x in layout.values()),
            "struct_type": struct_type.split(" ", 1)[1], "fields": result,
            "control_path": control_path(ast, path, require_inside=False),
            "member_identity_basis": "exact_alias_and_corroborating_member_access_tokens",
            "model_domain": "defined_binary_inputs_only", "guard_feasibility": "not_proven",
            "observation": "rhs_at_assignment_evaluation_not_final_target"}


def audit_omitted_structured_patterns(ast, index, graph):
    omissions, _ = audit_omissions(ast, index, graph)
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    types = Types(ast)
    require(not types.truncated, "type_scan_budget")
    params, seen = inventory(ast), observed_members(ast, types)
    items = []
    candidates = positions = 0
    for receipt in omissions["items"]:
        if receipt["family"] != "structured_member_setter":
            continue
        row = dict(receipt)
        items.append(row)
        try:
            require(isinstance(receipt["instance"], str), "unproven_instance")
            candidate = expand(ast, receipt, resolver.resolve_exact, raw, declared, params, types, seen)
        except Unsupported as exc:
            row["reason"] = str(exc)
            continue
        candidates += 1
        positions += candidate["packed_width"]
        require(positions <= MAX_MAPPED_POSITIONS, "pattern_coordinate_budget")
        row["candidate"] = candidate
    return {"schema_version": 1, "scope": "pr146_omitted_structured_assignment_pattern",
            "items": items, "counts": {"sites": len(items), "candidates": candidates,
                                      "refused": len(items) - candidates, "mapped_positions": positions},
            "historical_graph_promoted": False, "new_historical_edges": 0}, omissions
