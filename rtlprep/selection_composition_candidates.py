"""PR129: exact, statement-local selection composition; no historical promotion.

Three narrow families: 32-way binary gated read, package enum bit projection,
32x5 packed word copy. The finite selector domain is not a reachability proof.
"""
from collections import Counter
from .addition_candidates import endpoint
from .array_dependencies import Unsupported, layout
from .bit_width_literals import literal_width
from .constant_indices import evaluate
from .dynamic_conversion_candidates import at_pointer, require
from .enum_conversion_candidates import enum_definition, enum_table
from .shared_capture_preparation import _Preparation
from .typed_layout import TOKEN, Types

MAX_ROWS = 2000
MAX_COORDINATES = 32768


def obj(value):
    return value if isinstance(value, dict) else {}


def kind(value):
    return obj(value).get("kind")


def family(node):
    lhs, rhs = obj(node.get("left")), obj(node.get("right"))
    if lhs.get("kind") != "NamedValue":
        return None
    if rhs.get("kind") == "BinaryOp" and rhs.get("op") == "BinaryAnd":
        if any(kind(rhs.get(k)) == "ElementSelect" and
               kind(obj(rhs.get(k)).get("selector")) == "NamedValue" for k in ("left", "right")):
            return "gated_dynamic_bit"
    if rhs.get("kind") == "ElementSelect" and kind(rhs.get("value")) == "NamedValue":
        typ = rhs["value"].get("type")
        if isinstance(typ, str) and TOKEN.fullmatch(typ):
            return "package_enum_bit"
        t = layout(typ)
        if t is not None and len(t[1]) == 2 and not t[2]:
            return "fixed_packed_word"
    return None


def runtime(*nodes):
    require(all(isinstance(n, dict) and "constant" not in n for n in nodes),
            "unexpected_runtime_constant_tag")


def fixed_literal(e, upper):
    require(kind(e) == "IntegerLiteral" and e.get("type") == "int"
            and literal_width(e) == 32, "unproven_fixed_selector_literal")
    v = evaluate(e, {})
    require(type(v) is int and 0 <= v <= upper, "fixed_selector_outside_domain")
    return v


def whole(e, typ, resolve, raw, declared):
    require(kind(e) == "NamedValue" and e.get("type") == typ,
            "unsupported_whole_endpoint_type")
    runtime(e)
    ep = endpoint(e, resolve, raw, declared)
    require(not ep["outer_packed_indices"], "whole_endpoint_has_outer_indices")
    return ep


def pair(src, bit, dst, dest, role):
    return {"source": src["signal"], "source_packed_indices": src["outer_packed_indices"],
            "source_bit": bit, "target": dst["signal"],
            "target_packed_indices": dst["outer_packed_indices"], "target_bit": dest,
            "role": role}


def disjoint(*endpoints):
    require(len({e["signal"] for e in endpoints}) == len(endpoints),
            "overlapping_endpoint_identity")


def expand(node, context, types, resolve, raw, declared):
    require(context == "continuous" and node.get("kind") == "Assignment"
            and node.get("isNonBlocking") is False and node.get("op") is None
            and node.get("timingControl") is None, "not_plain_continuous_assignment")
    f = family(node)
    require(f is not None, "unsupported_selection_composition_shape")
    lhs, rhs = node["left"], node["right"]
    typ = "logic[4:0]" if f == "fixed_packed_word" else "logic"
    require(node.get("type") == lhs.get("type") == rhs.get("type") == typ,
            "selection_result_type_disagreement")
    dst = whole(lhs, typ, resolve, raw, declared)
    runtime(rhs)
    if f == "gated_dynamic_bit":
        operands = [obj(rhs.get(k)) for k in ("left", "right")]
        selected = [i for i, e in enumerate(operands) if kind(e) == "ElementSelect"]
        require(len(selected) == 1, "requires_one_dynamic_read")
        i = selected[0]
        read, gate_expr = operands[i], operands[1-i]
        require(read.get("type") == "logic", "dynamic_read_result_type_disagreement")
        runtime(read)
        data = whole(obj(read.get("value")), "logic[31:0]", resolve, raw, declared)
        selector = whole(obj(read.get("selector")), "logic[4:0]", resolve, raw, declared)
        gate = whole(gate_expr, "logic", resolve, raw, declared)
        disjoint(dst, data, selector, gate)
        require(data["bits_lsb_first"] == list(range(32)) and
                selector["bits_lsb_first"] == list(range(5)) and
                gate["bits_lsb_first"] == dst["bits_lsb_first"] == [0],
                "gated_read_coordinate_disagreement")
        model = {"operator": "BinaryAnd", "selection_operand": i,
                 "gate": gate["signal"], "data": data["signal"],
                 "selector": selector["signal"], "selector_width": 5,
                 "choices": [{"selector_value": j, "data_bit": j} for j in range(32)],
                 "out_of_range_binary_selector": False, "gate_zero_local_result": 0}
        pairs = ([pair(gate, 0, dst, 0, "gate")] +
                 [pair(data, b, dst, 0, "conditional_data") for b in range(32)] +
                 [pair(selector, b, dst, 0, "selector") for b in range(5)])
    elif f == "fixed_packed_word":
        base = obj(rhs.get("value"))
        runtime(base)
        require(base.get("type") == "logic[31:0][4:0]", "unsupported_packed_word_layout")
        lane = fixed_literal(rhs.get("selector"), 31)
        src = endpoint(rhs, resolve, raw, declared)
        disjoint(dst, src)
        require(src["outer_packed_indices"] == [lane] and
                src["bits_lsb_first"] == dst["bits_lsb_first"] == list(range(5)),
                "packed_word_coordinate_disagreement")
        model = {"source": src["signal"], "outer_index": lane,
                 "inner_bits_lsb_first": list(range(5)), "declared_shape": [32, 5]}
        pairs = [pair(src, b, dst, b, "positional") for b in range(5)]
    else:
        base = obj(rhs.get("value"))
        runtime(base)
        enum = enum_definition(base.get("type"), types)
        require(enum is not None, "unproven_exact_package_enum")
        token, definition = enum
        canonical, width, table = enum_table(definition)
        require(types.resolve(base.get("type")) == canonical, "enum_base_type_disagreement")
        name = resolve(base)
        require(name is not None and raw.get(name) == base.get("type"),
                "unproven_exact_enum_signal_identity")
        bit = fixed_literal(rhs.get("selector"), width-1)
        src = {"signal": name, "outer_packed_indices": []}
        disjoint(dst, src)
        require(dst["bits_lsb_first"] == [0], "enum_target_coordinate_disagreement")
        model = {"source": name, "enum_type": token.split(" ", 1)[1],
                 "base_type": canonical, "width": width, "selected_bit": bit,
                 "declared_encodings": sorted(v for _, v, _ in table.values()),
                 "reachability": "not_proven"}
        pairs = [pair(src, bit, dst, 0, "positional")]
    return {"family": f, "target": dst, "model": model, "pairs": pairs,
            "potential_pairs": len(pairs), "model_domain": "defined_binary_inputs_only",
            "guard_feasibility": "not_proven", "priority": "not_proven", "timing": "not_proven",
            "functional_influence": "not_proven", "permanent_constant": "not_inferred"}


def audit_selection_composition(ast, index, graph, *, _prepared=None):
    p = _Preparation(ast, index, graph) if _prepared is None else _prepared
    census, residual, replay, cap, resolver, raw, declared, _, flat, edges = p.common(ast,index,graph)
    types = Types(ast)
    if types.truncated:
        raise ValueError("package_inventory_budget")
    rows = []
    count = 0
    for occ in census["items"]:
        node = at_pointer(ast, occ["ast_path"])
        f = family(node)
        if f is None:
            continue
        if len(rows) >= MAX_ROWS:
            raise ValueError("selection_composition_row_budget")
        row = {k: occ[k] for k in ("ast_path","instance","context","source",
                                    "historical_status","flat_assignment_id")}
        i = row["flat_assignment_id"]
        row.update(family=f, coverage="partial", historical_residual=i in residual)
        try:
            require(i is not None and i in cap, "missing_exact_capture")
            original, owner, partial = cap[i]
            require(original is node and owner == row["instance"], "capture_identity_disagreement")
            require(not partial, "unsupported_procedural_context")
            candidate = expand(node,row["context"],types,lambda e:resolver.resolve_exact(owner,e),raw,declared)
            h = flat["items"][i]
            require(h["target"] == candidate["target"]["signal"] and
                    replay["items"][i]["target_selection"] == {"kind":"whole"},
                    "historical_target_selection_disagreement")
            require(h["coverage"] == "partial" and h["edge_count"] == 0 and
                    not edges[i] and h["constant_target_bits"] == [],
                    "historical_position_evidence_outside_scope")
        except Unsupported as exc:
            row["reason"] = str(exc)
        else:
            count += candidate["potential_pairs"]
            if count > MAX_COORDINATES:
                raise ValueError("selection_composition_coordinate_budget")
            row.update(coverage="selection_composition_candidates", candidate=candidate)
        rows.append(row)
    good = [r for r in rows if "candidate" in r]
    return {"schema_version": 1, "scope": "bounded_selection_composition",
            "counts": {"roots": len(rows), "supported": len(good), "partial": len(rows)-len(good),
                       "supported_residual": sum(r["historical_residual"] for r in good),
                       "supported_by_family": dict(Counter(r["family"] for r in good)),
                       "potential_pairs": count, "truncated": False},
            "items": rows, "partial_reasons": dict(Counter(r["reason"] for r in rows if "reason" in r)),
            "historical_replay_exact": True, "historical_graph_promoted": False,
            "new_historical_edges": 0, "design_coverage": "not_measured", "functional_influence": "not_proven"}
