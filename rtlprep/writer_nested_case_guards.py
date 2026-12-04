"""Model writer paths through a nested one-hot-zero scalar dispatch."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_scalar_tree_candidates import binary_tree_model
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_case_guards import binary_case, check_prefix
from .writer_nested_if_guards import direct_statements, position


def one_hot_dispatch(node, path, ordinal, resolve, raw):
    selector = node["expr"]
    require(node.get("kind") == "Case" and node.get("condition") == "Normal"
            and selector.get("type") == "logic" and literal_leaf(selector)
            and constant_value(selector, 1)["constant"] == 1,
            "writer_dispatch_requires_binary_one_selector")
    items = node["items"]
    require(0 <= ordinal < len(items) <= 16, "writer_dispatch_label_budget")
    labels = []
    for i, arm in enumerate(items):
        args = arm.get("expressions")
        require(isinstance(args, list) and len(args) == 1, "writer_dispatch_requires_one_label")
        expr = args[0]
        require(expr.get("kind") == "NamedValue" and expr.get("type") == "logic" and "constant" not in expr,
                "writer_dispatch_requires_named_scalar_labels")
        labels.append({"ast_path": f"{path}/items/{i}/expressions/0", **endpoint(expr, resolve, raw)})
    require(len({label["signal"] for label in labels}) == len(labels), "writer_dispatch_aliasing_labels")
    return {"kind": "one_hot_zero_dispatch", "ast_path": path, "selector_ast_path": path + "/expr",
            "domain_assumption": "at_most_one_true_label", "condition_ast_path": labels[ordinal]["ast_path"],
            "labels": labels, "required_mask": 1 << ordinal, "selected_item": ordinal}


def scalar_guard(expr, control, resolve, raw):
    model = binary_tree_model(expr, resolve, raw, min_operators=0)
    branch = control["branch"]
    require(branch in ("ifTrue", "ifFalse"), "writer_dispatch_requires_if_arm")
    return {"kind": "if_guard", "condition_ast_path": control["condition_ast_path"],
            "required_value": int(branch == "ifTrue"), **model}


def statements_at(ast, parent):
    node = at(ast, parent)
    return direct_statements(ast, parent) if node.get("kind") == "Block" else [(parent, node)]


def expand(ast, early, late, target, resolve, raw, types):
    a, b = early["ancestry"], late["ancestry"]
    controls = b["controls"]
    require(len(controls) in (5, 6) and controls[0]["kind"] == "Case" and controls[0]["branch"] == "items"
            and a["controls"] in ([], controls[:1]) and all(c["kind"] == "Conditional" for c in controls[1:4]),
            "writer_dispatch_requires_supported_control_chain")
    require((controls[4]["kind"] == "Case" and controls[4]["branch"] == "items"
             and (len(controls) == 5 or controls[5]["kind"] == "Conditional"))
            or (len(controls) == 5 and controls[4]["kind"] == "Conditional"),
            "writer_dispatch_requires_supported_terminal_path")
    require(all(at(ast, c["condition_ast_path"]).get("kind") == "NamedValue" for c in controls[1:4]),
            "writer_dispatch_requires_named_prefix_conditions")
    root, outer = a["process_ast_path"], controls[0]
    require(root == b["process_ast_path"] and at(ast, root).get("procedureKind") == "AlwaysComb",
            "writer_dispatch_requires_shared_combinational_process")
    top = direct_statements(ast, root + "/body")
    at_case = position(top, outer["ast_path"])
    arm = outer["ast_path"] + f"/items/{outer['item_index']}/stmt"
    sequence = statements_at(ast, arm)
    first_guard = position(sequence, controls[1]["ast_path"])
    earlier_statements = sequence[:first_guard] if a["controls"] else top[:at_case]
    start = position(earlier_statements, early["ast_path"].removesuffix("/expr"))
    prefixes = [top[:at_case]]
    path_model = []
    for control in controls[1:]:
        path = control["ast_path"]
        index = position(sequence, path)
        prefixes.append(sequence[:index])
        if control["kind"] == "Case":
            item = control["item_index"]
            path_model.append(one_hot_dispatch(at(ast, path), path, item, resolve, raw))
            next_path = path + f"/items/{item}/stmt"
        else:
            expr = at(ast, control["condition_ast_path"])
            path_model.append(scalar_guard(expr, control, resolve, raw))
            next_path = path + "/" + control["branch"]
        sequence = statements_at(ast, next_path)
    stop = position(sequence, late["ast_path"].removesuffix("/expr"))
    prefixes.append(sequence[:stop + 1])
    for seq in prefixes:
        check_prefix([s for _, s in seq], additional_kinds=("Case", "Empty", "Concatenation"))
    for site, statements, i in ((early, earlier_statements, start), (late, sequence, stop)):
        path, node = statements[i]
        require(node.get("kind") == "ExpressionStatement" and site["ast_path"] == path + "/expr"
                and node["expr"].get("kind") == "Assignment" and resolve(node["expr"]["left"]) == target,
                "writer_dispatch_target_disagreement")
    case = binary_case(ast, outer["ast_path"], resolve, raw, types)
    labels = case["labels_by_item"][outer["item_index"]]
    return {"case_ast_path": outer["ast_path"], "case_selector": case["selector"],
            "case_selector_ast_path": case["selector_ast_path"], "case_selector_width": case["width"],
            "case_label_ast_paths": [label["ast_path"] for label in labels],
            "selector_values": sorted(label["value"] for label in labels), "ordered_conditions": path_model}


def audit_writer_nested_case(ast, index, contexts, catalog):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and catalog["scope"] == "observed_writer_pair_evidence_catalog", "writer_dispatch_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_dispatch_type_budget")
    writers = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    rows, counts = [], Counter()
    for item in catalog["items"]:
        if item["semantic_status"] != "unresolved":
            continue
        target, early = item["target"], item["evidence_ast_path"]
        late = next(item[key] for key in ("first_ast_path", "second_ast_path") if item[key] != early)
        row = {"target": target, "early_ast_path": early, "later_ast_path": late,
               "prior_receipts": item["semantic_receipts"]}
        a, b = writers[early], writers[late]
        try:
            require(a["instance"] == b["instance"], "writer_dispatch_instance_disagreement")
            row["candidate"] = expand(ast, a, b, target, lambda e: resolver.resolve_exact(a["instance"], e), raw, types)
        except Unsupported as exc:
            row["reason"] = str(exc)
            counts[row["reason"]] += 1
        rows.append(row)
    return {"scope": "observed_writer_nested_scalar_dispatch", "schema_version": 1,
            "items": rows, "qualified": len(rows) - sum(counts.values()), "unresolved": sum(counts.values()),
            "refusals_by_reason": dict(counts), "model_domain": "defined_binary_values_at_each_control_evaluation",
            "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
            "new_historical_edges": 0, "historical_graph_promoted": False}
