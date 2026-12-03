"""Binary, statement-local enum mux facts for PR146 condition receipts."""

import re
from collections import Counter

from .addition_candidates import endpoint
from .array_dependencies import Unsupported, layouts
from .capture_omissions import at, audit_omissions
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import corroborate, enum_definition, enum_table, literal
from .procedural_bit_copy_candidates import control_path
from .selection_composition_candidates import fixed_literal, kind, runtime
from .symbols import SignalResolver
from .typed_layout import Types, identity, raw_layouts


LOCAL_ENUM = re.compile(r"([0-9]{1,32}) ([A-Za-z_$][\w$]*)\.e\$[0-9]+", re.ASCII)
MAX_LOCAL_MEMBERS = 4096
MAX_CONTROL_BITS = 8
MAX_TABLE_ROWS = 32768


def local_enum(ast, path, token):
    match = LOCAL_ENUM.fullmatch(token) if isinstance(token, str) else None
    require(match is not None, "unproven_enum_type")
    parts = path.split("/")
    # The nearest instance is authoritative. Never search another instance
    # or recurse through generate scopes for a matching spelling.
    for stop in range(len(parts) - 1, 0, -1):
        prefix = "/".join(parts[:stop + 1])
        node = at(ast, prefix)
        if kind(node) != "Instance":
            continue
        body = node.get("body")
        require(kind(body) == "InstanceBody" and body.get("name") == match[2],
                "unproven_enum_owner")
        members = body.get("members")
        require(isinstance(members, list) and len(members) <= MAX_LOCAL_MEMBERS,
                "local_enum_member_budget")
        matches = [(i, member) for i, member in enumerate(members)
                   if isinstance(member, dict) and identity(member) == match[1]]
        require(len(matches) == 1, "unproven_local_enum_declaration")
        i, definition = matches[0]
        require(kind(definition) == "EnumType" and definition.get("name") == "",
                "unproven_local_enum_declaration")
        return definition, f"{prefix}/body/members/{i}"
    raise Unsupported("unproven_enum_owner")


def enum_result(ast, path, target_type, rhs_type, types):
    target_def = enum_definition(target_type, types)
    if target_def is not None:
        rhs_def = enum_definition(rhs_type, types)
        require(rhs_def is not None and rhs_def[0] == target_def[0]
                and rhs_def[1] is target_def[1], "enum_result_identity_disagreement")
        canonical, definition = target_def
        decl_path = package_enum_path(ast, definition)
    else:
        require(target_type == rhs_type, "enum_result_identity_disagreement")
        definition, decl_path = local_enum(ast, path, target_type)
        canonical = target_type
    return canonical.split(" ", 1)[1], definition, decl_path


def package_enum_path(ast, definition):
    packages = []
    for i, member in enumerate(ast["design"]["members"]):
        prefix = f"/design/members/{i}"
        if kind(member) == "Package":
            packages.append((prefix, member))
        elif kind(member) == "CompilationUnit":
            packages.extend((f"{prefix}/members/{j}", child)
                            for j, child in enumerate(member.get("members", [])) if kind(child) == "Package")
    paths = [f"{prefix}/members/{i}" for prefix, package in packages
             for i, candidate in enumerate(package.get("members", [])) if candidate is definition]
    require(len(paths) == 1, "unproven_package_enum_provenance")
    return paths[0]


def binary_guard(expr, resolve, raw, declared):
    runtime(expr)
    require(expr.get("type") == "logic", "unsupported_condition_type")
    if kind(expr) == "ElementSelect":
        selection, model, compare = expr, "selected_bit", 1
        selected_path = ""
    else:
        require(kind(expr) == "BinaryOp" and expr.get("op") == "Equality"
                and kind(expr.get("left")) == "RangeSelect", "unsupported_condition_shape")
        selection, model = expr["left"], "selected_range_equality"
        selected_path = "/left"
    runtime(selection, selection.get("value"))
    require(kind(selection.get("value")) == "NamedValue", "unsupported_condition_base")
    source = endpoint(selection, resolve, raw, declared)
    bits = source["bits_lsb_first"]
    require(not source["outer_packed_indices"] and source["declared_type"].startswith("logic[")
            and 0 < len(bits) <= MAX_CONTROL_BITS, "unsupported_condition_layout")
    if model == "selected_bit":
        require(len(bits) == 1 and fixed_literal(selection.get("selector"), 65535) == bits[0],
                "condition_coordinate_disagreement")
    else:
        lo = fixed_literal(selection.get("right"), 65535)
        hi = fixed_literal(selection.get("left"), 65535)
        require(selection.get("selectionKind") == "Simple" and bits == list(range(lo, hi + 1))
                and selection.get("type") == f"logic[{hi}:{lo}]", "condition_coordinate_disagreement")
        n = len(bits)
        constant = expr.get("right")
        require(kind(constant) == "Conversion" and constant.get("type") == f"logic[{n - 1}:0]"
                and constant.get("isImplicit", True) is True, "unsupported_equality_constant")
        operand = constant.get("operand")
        require(kind(operand) == "IntegerLiteral" and operand.get("type") == f"bit[{n - 1}:0]",
                "unsupported_equality_literal")
        compare = literal(operand.get("value"), n)
        corroborate(operand, compare, n)
        corroborate(constant, compare, n)
    return {"kind": model, "signal": source["signal"], "bits_lsb_first": bits,
            "compare_value": compare}, selected_path


def branch(expr, rhs_type, resolve, table, width):
    require(kind(expr) == "NamedValue" and expr.get("type") == rhs_type
            and resolve(expr) is None and isinstance(expr.get("symbol"), str)
            and expr["symbol"] in table, "unproven_enum_member")
    name, value, method = table[expr["symbol"]]
    corroborate(expr, value, width)
    return {"member": name, "value": value, "encoding_method": method}


def expand(ast, row, resolve, raw, declared, types):
    path = row["ast_path"]
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    require(row["context"] == "AlwaysComb" and kind(lhs) == "NamedValue"
            and node.get("type") == lhs.get("type") and node.get("isNonBlocking") is False
            and node.get("op") is None and node.get("timingControl") is None
            and kind(rhs) == "ConditionalOp", "unsupported_assignment")
    runtime(lhs, rhs)
    conditions = rhs.get("conditions")
    require(isinstance(conditions, list) and len(conditions) == 1
            and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"},
            "requires_single_plain_condition")
    target = resolve(lhs)
    require(target is not None and raw.get(target) == lhs["type"], "unproven_enum_target")
    name, definition, declaration_path = enum_result(ast, path, lhs["type"], rhs.get("type"), types)
    _, width, table = enum_table(definition)
    guard, selection_path = binary_guard(conditions[0]["expr"], resolve, raw, declared)
    require(guard["signal"] != target, "overlapping_endpoint_identity")
    guard_path = "/right/conditions/0/expr"
    receipts = row["selection_receipts"]
    require(len(receipts) == 1 and receipts[0]["path"] == guard_path + selection_path,
            "condition_receipt_disagreement")
    branches = {label: branch(rhs.get(side), rhs["type"], resolve, table, width)
                for label, side in (("true", "left"), ("false", "right"))}
    valuations = []
    for encoding in range(1 << len(guard["bits_lsb_first"])):
        taken = "true" if encoding == guard["compare_value"] else "false"
        value = branches[taken]["value"]
        valuations.append({"guard_encoding": encoding, "branch": taken, "assigned_value": value,
                           "bits_lsb_first": [(value >> i) & 1 for i in range(width)]})
    return {
        "target": {"signal": target, "bits_lsb_first": list(range(width)), "enum_type": name},
        "guard": guard,
        "branches": branches,
        "truth_table": valuations,
        "control_path": control_path(ast, path, require_inside=False),
        "provenance": {
            "condition_ast_path": path + guard_path,
            "selection_ast_path": path + guard_path + selection_path,
            "target_ast_path": path + "/left",
            "enum_declaration_ast_path": declaration_path,
            "branch_ast_paths": {"true": path + "/right/left", "false": path + "/right/right"},
        },
        "model_domain": "defined_binary_inputs_only",
        "observation": "rhs_at_assignment_evaluation_not_final_target",
        "guard_feasibility": "not_proven",
        "priority": "not_proven",
        "functional_influence": "not_proven",
        "timing": "not_proven",
    }


def audit_omitted_enum_mux(ast, index, graph):
    """Revalidate the census; account for every PR146 condition receipt."""
    omissions, _ = audit_omissions(ast, index, graph)
    types = Types(ast)
    require(not types.truncated, "type_scan_budget")
    resolver = SignalResolver(ast, index)
    raw, declared = raw_layouts(index), layouts(index)
    items = []
    counts = Counter(candidates=0, refused=0, valuations=0)
    for receipt in omissions["items"]:
        if receipt["family"] != "conditional_condition":
            continue
        row = dict(receipt)
        items.append(row)
        owner = receipt["instance"]
        try:
            require(isinstance(owner, str), "unproven_instance")
            candidate = expand(ast, receipt, lambda e: resolver.resolve_exact(owner, e),
                               raw, declared, types)
        except Unsupported as exc:
            row["reason"] = str(exc)
            counts["refused"] += 1
            continue
        counts["valuations"] += len(candidate["truth_table"])
        require(counts["valuations"] <= MAX_TABLE_ROWS, "enum_mux_table_budget")
        counts["candidates"] += 1
        row["candidate"] = candidate
    return {
        "schema_version": 1,
        "scope": "pr146_omitted_condition_statement_local_enum_mux",
        "items": items,
        "counts": dict(counts, sites=len(items)),
        "historical_graph_promoted": False,
        "new_historical_edges": 0,
    }, omissions
