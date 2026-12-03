"""Compose one binary case arm with a scalar if at its own evaluation site."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_scalar_tree_candidates import binary_tree_model
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_case_guards import binary_case, check_prefix


def project_guard(expr, resolve, raw):
    require("constant" not in expr, "constant_if_requires_instance_provenance")
    lhs, rhs = expr.get("left"), expr.get("right")
    if expr.get("kind") == "BinaryOp" and expr.get("op") == "Equality" and literal_leaf(rhs):
        require(expr.get("type") == lhs.get("type") == rhs.get("type") == "logic"
                and lhs.get("kind") == "NamedValue", "unsupported_scalar_literal_if")
        constant = constant_value(rhs, 1)
        model = binary_tree_model(lhs, resolve, raw, min_operators=0)
        return model["inputs"], "".join("1" if int(v) == constant["constant"] else "0" for v in "01")
    model = binary_tree_model(expr, resolve, raw, min_operators=0)
    return model["inputs"], model["output_by_input_mask"]


def direct_statements(ast, path):
    block = at(ast, path)
    require(block.get("kind") == "Block" and block.get("blockKind") == "Sequential",
            "writer_nested_if_requires_sequential_block")
    body = block["body"]
    if body.get("kind") in ("List", "StatementList"):
        return [(f"{path}/body/list/{i}", s) for i, s in enumerate(body["list"])]
    return [(path + "/body", body)]


def position(statements, expected):
    for i, (path, _) in enumerate(statements):
        if path == expected:
            return i
    raise Unsupported("writer_nested_if_requires_direct_statement")


def expand(ast, early, later, target, resolve, raw, types):
    a, b = early["ancestry"], later["ancestry"]
    earlier, later_controls = a["controls"], b["controls"]
    require(len(later_controls) == 2 and earlier in ([], later_controls[:1]),
            "writer_nested_if_requires_single_inner_control")
    case, guard = later_controls
    require(case["kind"] == "Case" and case["branch"] == "items" and guard["kind"] == "Conditional",
            "writer_nested_if_requires_single_inner_control")
    process = a["process_ast_path"]
    require(process == b["process_ast_path"] and at(ast, process).get("procedureKind") == "AlwaysComb",
            "writer_nested_if_requires_same_process")
    case_path, guard_path = case["ast_path"], guard["ast_path"]
    arm_path = case_path + f"/items/{case['item_index']}/stmt"
    top, arm = [direct_statements(ast, p) for p in (process + "/body", arm_path)]
    case_index, guard_index = [position(rows, p) for rows, p in ((top, case_path), (arm, guard_path))]
    boundary = top[:case_index] if not earlier else arm[:guard_index]
    early_index = position(boundary, early["ast_path"].removesuffix("/expr"))
    branch = guard["branch"]
    require(branch in ("ifTrue", "ifFalse"), "writer_nested_if_unknown_arm")
    chosen = guard_path + "/" + branch
    arm_node = at(ast, chosen)
    chosen_statements = direct_statements(ast, chosen) if arm_node.get("kind") == "Block" else [(chosen, arm_node)]
    late_index = position(chosen_statements, later["ast_path"].removesuffix("/expr"))
    for site, statements, index in ((early, boundary, early_index), (later, chosen_statements, late_index)):
        path, node = statements[index]
        require(node.get("kind") == "ExpressionStatement" and site["ast_path"] == path + "/expr"
                and node["expr"].get("kind") == "Assignment" and resolve(node["expr"]["left"]) == target,
                "writer_nested_if_target_disagreement")
    condition = at(ast, guard["condition_ast_path"])
    inputs, table = project_guard(condition, resolve, raw)
    for statements in (top[:case_index], arm[:guard_index], chosen_statements[:late_index + 1]):
        check_prefix([s for _, s in statements], additional_kinds=("Case", "Empty", "Concatenation"))
    case_model = binary_case(ast, case_path, resolve, raw, types)
    labels = case_model["labels_by_item"][case["item_index"]]
    return {
        "case_ast_path": case_path, "case_selector_ast_path": case_model["selector_ast_path"],
        "case_selector": case_model["selector"], "case_selector_width": case_model["width"],
        "selector_values": sorted(label["value"] for label in labels),
        "case_label_ast_paths": [label["ast_path"] for label in labels],
        "condition_ast_path": guard["condition_ast_path"], "branch": branch,
        "inputs": inputs, "if_value_by_input_mask": table,
        "selected_masks": [i for i, v in enumerate(table) if v == ("1" if branch == "ifTrue" else "0")],
    }


def audit_writer_nested_if(ast, index, contexts, previous):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and previous["scope"] == "observed_writer_binary_case_guards", "writer_nested_if_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_nested_if_type_budget")
    rows = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    report, refusals = [], Counter()
    for item in previous["items"]:
        if "candidate" in item:
            continue
        a, b = [rows[item[k]] for k in ("early_ast_path", "later_ast_path")]
        row = {k: v for k, v in item.items() if k != "reason"}
        row["prior_refusal"] = item["reason"]
        owner = a["instance"]
        try:
            require(owner == b["instance"], "writer_nested_if_instance_disagreement")
            row["candidate"] = expand(ast, a, b, item["target"],
                                      lambda e: resolver.resolve_exact(owner, e), raw, types)
        except Unsupported as exc:
            row["reason"] = str(exc)
            refusals[row["reason"]] += 1
        report.append(row)
    return {
        "scope": "observed_writer_binary_nested_if_guards", "schema_version": 1,
        "items": report, "qualified": len(report) - sum(refusals.values()),
        "unresolved": sum(refusals.values()), "refusals_by_reason": dict(refusals),
        "model_domain": "defined_binary_values_at_each_control_evaluation",
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
        "historical_graph_promoted": False, "new_historical_edges": 0,
    }
