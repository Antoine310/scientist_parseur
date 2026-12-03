"""Conjoin scalar if-arm requirements while retaining separate read sites."""
from collections import Counter
import itertools

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import endpoint, require
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_case_guards import binary_case, check_prefix
from .writer_nested_if_guards import direct_statements, position


def local_masks(reads):
    return [{"values_at_reads": list(values), "path_admitted": all(
        v == r["required_value"] for v, r in zip(values, reads))}
            for values in itertools.product((0, 1), repeat=len(reads))]


def taken_value(control):
    require(control["branch"] in ("ifTrue", "ifFalse"), "writer_if_chain_unproven_branch")
    return int(control["branch"] == "ifTrue")


def scalar_projection(expr, resolve, raw):
    require(expr.get("kind") == "NamedValue" and expr.get("type") == "logic" and "constant" not in expr,
            "writer_if_chain_requires_runtime_scalar")
    return endpoint(expr, resolve, raw)


def expand(ast, early, later, target, resolve, raw, types, *, project=scalar_projection):
    initial, destination = early["ancestry"], later["ancestry"]
    controls = destination["controls"]
    require(not initial["controls"] and 3 <= len(controls) <= 4
            and controls[0]["kind"] == "Case" and controls[0]["branch"] == "items"
            and all(c["kind"] == "Conditional" for c in controls[1:]),
            "writer_if_chain_requires_short_direct_scalar_path")
    case, *chain = controls
    process = initial["process_ast_path"]
    require(process == destination["process_ast_path"] and at(ast, process).get("procedureKind") == "AlwaysComb",
            "writer_if_chain_requires_same_combinational_process")
    top = direct_statements(ast, process + "/body")
    case_index = position(top, case["ast_path"])
    start = position(top[:case_index], early["ast_path"].removesuffix("/expr"))
    prefixes = [top[:case_index]]
    arm_path = case["ast_path"] + f"/items/{case['item_index']}/stmt"
    sequence = direct_statements(ast, arm_path)
    reads = []
    for control in chain:
        pred_path = control["condition_ast_path"]
        expr = at(ast, pred_path)
        read = project(expr, resolve, raw)
        reads.append({"condition_ast_path": pred_path, "required_value": taken_value(control), **read})
        at_if = position(sequence, control["ast_path"])
        prefixes.append(sequence[:at_if])
        selected = control["ast_path"] + "/" + control["branch"]
        node = at(ast, selected)
        sequence = direct_statements(ast, selected) if node.get("kind") == "Block" else [(selected, node)]
    stop = position(sequence, later["ast_path"].removesuffix("/expr"))
    prefixes.append(sequence[:stop + 1])
    for seq in prefixes:
        check_prefix([s for _, s in seq], additional_kinds=("Case", "Empty", "Concatenation"))
    for site, statements, i in ((early, top, start), (later, sequence, stop)):
        path, node = statements[i]
        require(node.get("kind") == "ExpressionStatement" and site["ast_path"] == path + "/expr"
                and node["expr"].get("kind") == "Assignment" and resolve(node["expr"]["left"]) == target,
                "writer_if_chain_target_disagreement")
    case_model = binary_case(ast, case["ast_path"], resolve, raw, types)
    labels = case_model["labels_by_item"][case["item_index"]]
    return {
        "case_ast_path": case["ast_path"], "case_selector": case_model["selector"],
        "case_selector_ast_path": case_model["selector_ast_path"], "case_selector_width": case_model["width"],
        "selector_values": sorted(label["value"] for label in labels),
        "case_label_ast_paths": [label["ast_path"] for label in labels],
        "ordered_reads": reads, "valuations_at_control_sites": local_masks(reads),
    }


def audit_writer_if_chains(ast, index, contexts, previous):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and previous["scope"] == "observed_writer_instance_parameter_guards", "writer_if_chain_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_if_chain_type_budget")
    writers = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    rows, counts = [], Counter()
    for item in previous["items"]:
        if item["status"] != "unresolved":
            continue
        a, b = [writers[item[key]] for key in ("early_ast_path", "later_ast_path")]
        row = {k: item[k] for k in ("target", "early_ast_path", "later_ast_path", "prior_refusal",
                                    "nested_if_refusal", "guard_refusals")}
        try:
            require(a["instance"] == b["instance"], "writer_if_chain_instance_disagreement")
            row["candidate"] = expand(ast, a, b, item["target"],
                                      lambda node: resolver.resolve_exact(a["instance"], node), raw, types)
        except Unsupported as exc:
            row["reason"] = str(exc)
            counts[row["reason"]] += 1
        rows.append(row)
    return {
        "scope": "observed_writer_short_scalar_if_chains", "schema_version": 1,
        "items": rows, "qualified": len(rows) - sum(counts.values()), "unresolved": sum(counts.values()),
        "refusals_by_reason": dict(counts), "model_domain": "defined_binary_values_at_each_control_evaluation",
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
        "new_historical_edges": 0, "historical_graph_promoted": False,
    }
