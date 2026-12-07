"""Binary selector conditions for pairs of writers around a plain enum case."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import enum_table
from .omitted_enum_mux_candidates import branch, enum_result
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts


ORDERED = "ordered_statement_list_if_both_execute"
MAX_PREFIX_NODES = 1024
PREFIX_KINDS = {
    "Block", "List", "StatementList", "ExpressionStatement", "Conditional",
    "Assignment", "NamedValue", "IntegerLiteral", "UnbasedUnsizedIntegerLiteral",
    "Conversion", "BinaryOp", "UnaryOp", "ElementSelect", "RangeSelect", "ConditionalOp",
}


def check_prefix(statements, *, additional_kinds=()):
    """Refuse intervening constructs that can transfer control or suspend execution."""
    stack = list(statements)
    seen = 0
    while stack:
        node = stack.pop()
        seen += 1
        require(seen <= MAX_PREFIX_NODES, "writer_case_prefix_budget")
        if isinstance(node, list):
            stack.extend(x for x in node if isinstance(x, (dict, list)))
        elif isinstance(node, dict):
            kind = node.get("kind")
            require(kind is None or kind in PREFIX_KINDS or kind in additional_kinds, "unsupported_writer_case_prefix")
            if kind == "Block":
                require(node.get("blockKind") == "Sequential", "unsupported_writer_case_prefix")
            elif kind == "Assignment":
                require(node.get("timingControl") is None and node.get("isNonBlocking") is False,
                        "unsupported_writer_case_prefix")
            stack.extend(x for x in node.values() if isinstance(x, (dict, list)))


def statement_index(path, prefix, suffix=""):
    require(path.startswith(prefix) and (not suffix or path.endswith(suffix)),
            "writer_case_requires_direct_statement")
    index = path[len(prefix):len(path) - len(suffix)]
    require(index.isdecimal(), "writer_case_requires_direct_statement")
    return int(index)


def binary_case(ast, control_path, resolve, raw, types):
    case = at(ast, control_path)
    require(case["kind"] == "Case" and case.get("condition") == "Normal"
            and case.get("check") in ("Unique", "Priority", "Unique0", "None", None),
            "unsupported_writer_case_mode")
    selector = case["expr"]
    require(selector.get("kind") == "NamedValue" and "constant" not in selector,
            "unsupported_writer_case_selector")
    typ = selector.get("type")
    signal = resolve(selector)
    require(signal is not None and raw.get(signal) == typ, "unproven_writer_case_selector")
    name, definition, declaration_path = enum_result(ast, control_path, typ, typ, types)
    _, width, table = enum_table(definition)
    arms = []
    used = set()
    for i, arm in enumerate(case["items"]):
        labels = []
        require(arm["expressions"], "missing_writer_case_labels")
        for j, expr in enumerate(arm["expressions"]):
            _, decl, _ = enum_result(ast, control_path, typ, expr.get("type"), types)
            require(decl is definition, "writer_case_enum_label_disagreement")
            label = branch(expr, expr["type"], resolve, table, width)
            require(label["value"] not in used, "overlapping_writer_case_labels")
            used.add(label["value"])
            labels.append({"ast_path": f"{control_path}/items/{i}/expressions/{j}", **label})
        arms.append(labels)
    return {
        "case_ast_path": control_path, "selector_ast_path": control_path + "/expr",
        "selector": signal, "enum_type": name, "enum_declaration_ast_path": declaration_path,
        "width": width, "labels_by_item": arms, "default_values": sorted(set(range(1 << width)) - used),
    }


def expand(ast, early, later, target, resolve, raw, types):
    first, second = early["ancestry"], later["ancestry"]
    require(not first["controls"] and len(second["controls"]) == 1
            and second["controls"][0]["kind"] == "Case", "writer_case_requires_one_case_guard")
    root = first["process_ast_path"]
    require(second["process_ast_path"] == root and at(ast, root).get("procedureKind") == "AlwaysComb",
            "writer_case_requires_same_combinational_process")
    control = second["controls"][0]
    control_path = control["ast_path"]
    top = root + "/body"
    body = at(ast, top)
    require(body.get("kind") == "Block" and body.get("blockKind") == "Sequential",
            "writer_case_requires_sequential_block")
    top += "/body"
    top_statements = at(ast, top)
    require(top_statements.get("kind") in ("List", "StatementList"),
            "writer_case_requires_direct_statement")
    start = statement_index(early["ast_path"], top + "/list/", "/expr")
    stop = statement_index(control_path, top + "/list/")
    require(start < stop, "writer_case_requires_initial_writer")
    check_prefix(top_statements["list"][:stop])
    index = control.get("item_index")
    arm = "/defaultCase" if index is None else f"/items/{index}/stmt"
    arm_path = control_path + arm
    block = at(ast, arm_path)
    require(block.get("kind") == "Block" and block.get("blockKind") == "Sequential",
            "writer_case_requires_sequential_block")
    statements = block["body"]
    require(statements.get("kind") in ("List", "StatementList"),
            "writer_case_requires_direct_statement")
    pos = statement_index(later["ast_path"], arm_path + "/body/list/", "/expr")
    check_prefix(statements["list"][:pos + 1])
    for statement in (top_statements["list"][start], statements["list"][pos]):
        require(statement.get("kind") == "ExpressionStatement"
                and statement["expr"].get("kind") == "Assignment"
                and resolve(statement["expr"]["left"]) == target, "writer_case_target_disagreement")
    case = binary_case(ast, control_path, resolve, raw, types)
    values = case["default_values"] if index is None else [x["value"] for x in case["labels_by_item"][index]]
    return case, {"arm_ast_path": arm_path, "item_index": index, "selector_values": sorted(values)}


def audit_writer_case_guards(ast, index, contexts, relations):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and relations["scope"] == "observed_writer_pair_syntax", "writer_case_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_case_type_budget")
    groups = {g["target"]: {r["ast_path"]: r for r in g["observed_direct_sites"]}
              for g in contexts["targets"]}
    rows, cases, counts = [], {}, Counter()
    for group in relations["targets"]:
        target = group["target"]
        writers = groups.pop(target)
        for pair in group["pairs"]:
            if pair["relation"] != ORDERED:
                continue
            a, b = pair["first_ast_path"], pair["second_ast_path"]
            early = pair["evidence_ast_path"]
            require(early in (a, b), "writer_case_invalid_order_evidence")
            late = b if early == a else a
            row = {"target": target, "early_ast_path": early, "later_ast_path": late}
            try:
                owner = writers[early]["instance"]
                require(owner == writers[late]["instance"], "writer_case_instance_disagreement")
                case, binding = expand(ast, writers[early], writers[late], target,
                                       lambda e: resolver.resolve_exact(owner, e), raw, types)
            except Unsupported as exc:
                row["reason"] = str(exc)
                counts[row["reason"]] += 1
            else:
                key = case["case_ast_path"]
                require(cases.setdefault(key, case) == case, "writer_case_shared_reasoning_disagreement")
                row["candidate"] = {"case_ast_path": key, **binding}
            rows.append(row)
    require(not groups, "writer_case_target_disagreement")
    return {
        "scope": "observed_writer_binary_case_guards", "schema_version": 1,
        "model_domain": "defined_binary_selector_at_case_entry",
        "cases": cases, "items": rows, "refusals_by_reason": dict(counts),
        "qualified": len(rows) - sum(counts.values()), "unresolved": sum(counts.values()),
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
        "new_historical_edges": 0, "historical_graph_promoted": False,
    }
