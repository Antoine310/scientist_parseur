"""Observed direct writer contexts around enum mux targets."""
from collections import defaultdict

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .symbols import SignalResolver


MAX_CONTEXT_DEPTH = 64
MAX_TARGETS = 64
MAX_WRITERS = 4096


def ancestry(ast, path, context):
    parts = path.split("/")
    require(path.startswith("/design/members/") and len(parts) <= MAX_CONTEXT_DEPTH,
            "writer_context_path_budget")
    root, controls = None, []
    for end in range(2, len(parts)):
        prefix = "/".join(parts[:end])
        node = at(ast, prefix)
        if not isinstance(node, dict):
            continue
        kind = node.get("kind")
        arm = parts[end]
        if kind in ("ProceduralBlock", "ContinuousAssign"):
            require(root is None and (node.get("procedureKind") if kind == "ProceduralBlock" else "continuous") == context,
                    "writer_process_identity_disagreement")
            root = prefix
        elif root is not None and kind == "Conditional":
            conditions = node.get("conditions")
            require(arm in ("ifTrue", "ifFalse") and isinstance(node.get(arm), dict)
                    and isinstance(conditions, list) and len(conditions) == 1
                    and isinstance(conditions[0], dict) and set(conditions[0]) == {"expr"},
                    "unsupported_writer_if_ancestry")
            controls.append({"ast_path": prefix, "kind": kind, "branch": arm,
                             "condition_ast_path": prefix + "/conditions/0/expr"})
        elif root is not None and kind == "Case":
            require(node.get("condition") in ("Normal", "Inside") and isinstance(node.get("expr"), dict),
                    "unsupported_writer_case_ancestry")
            control = {"ast_path": prefix, "kind": kind, "branch": arm, "mode": node["condition"],
                       "selector_ast_path": prefix + "/expr"}
            if arm == "defaultCase":
                require(isinstance(node.get(arm), dict), "missing_writer_default_case")
            else:
                tail = parts[end:]
                require(arm == "items" and len(tail) >= 3 and tail[1].isdigit() and tail[2] == "stmt"
                        and isinstance(node.get("items"), list) and int(tail[1]) < len(node["items"]),
                        "unsupported_writer_case_item")
                ordinal = int(tail[1])
                entry = node["items"][ordinal]
                require(isinstance(entry, dict) and isinstance(entry.get("expressions"), list)
                        and entry["expressions"], "unsupported_writer_case_labels")
                control.update(item_index=ordinal, labels_ast_path=prefix + f"/items/{ordinal}/expressions")
            controls.append(control)
        elif root is not None and kind not in ("Block", "List", "StatementList", "ExpressionStatement", None):
            raise Unsupported("unsupported_writer_ancestor")
    require(root is not None and at(ast, path).get("kind") == "Assignment", "missing_writer_process")
    return {"process_ast_path": root, "context": context, "controls": controls, "interpretation": "syntax_only"}


def audit_writer_context(ast, index, census, catalog, muxes):
    require(census["complete_within_scope"] is True and census["historical_replay_exact"] is True,
            "writer_context_requires_exact_census")
    require(catalog["scope"] == "non_selection_local_contract_catalog"
            and muxes["scope"] == "non_selection_exact_enum_mux", "writer_context_input_scope")
    resolver = SignalResolver(ast, index)
    targets = defaultdict(set)
    receipts = {r["ast_path"]: r for r in catalog["items"]}
    for row in muxes["items"]:
        if "candidate" not in row:
            continue
        path = row["ast_path"]
        require(receipts[path]["admission"] == "175", "writer_context_catalog_admission_mismatch")
        target = row["candidate"]["target"]["signal"]
        require(resolver.resolve_exact(row["instance"], at(ast, path)["left"]) == target,
                "writer_context_target_identity_mismatch")
        targets[target].add(path)
    require(len(targets) <= MAX_TARGETS, "writer_context_target_budget")

    observed = defaultdict(list)
    total = 0
    for row in census["items"]:
        if row["lhs_kind"] != "NamedValue" or not isinstance(row["instance"], str):
            continue
        path = row["ast_path"]
        node = at(ast, path)
        target = resolver.resolve_exact(row["instance"], node["left"])
        if target not in targets:
            continue
        occurrence = receipts.get(path)
        if occurrence is not None:
            require(occurrence["instance"] == row["instance"] and occurrence["source"] == row["source"],
                    "writer_context_catalog_receipt_mismatch")
        result = {k: row[k] for k in ("ast_path", "instance", "context", "source", "rhs_kind",
                                      "historical_status", "flat_assignment_id")}
        result["catalog_receipt_present"] = occurrence is not None
        result["local_admission"] = occurrence["admission"] if occurrence is not None else None
        try:
            result["ancestry"] = ancestry(ast, path, row["context"])
        except Unsupported as exc:
            result["ancestry_refusal"] = str(exc)
        observed[target].append(result)
        total += 1
        require(total <= MAX_WRITERS, "writer_context_row_budget")
    groups = []
    for target, roots in sorted(targets.items()):
        writers = sorted(observed[target], key=lambda row: row["ast_path"])
        require(roots <= {writer["ast_path"] for writer in writers}, "writer_context_census_disagreement")
        groups.append({"target": target, "enum_mux_sites": sorted(roots), "observed_direct_sites": writers})
    return {"schema_version": 1, "scope": "enum_mux_targets_observed_direct_writers",
            "target_count": len(groups), "writer_site_count": total, "targets": groups,
            "historical_graph_promoted": False, "new_historical_edges": 0, "writer_completeness": "not_proven",
            "guard_feasibility": "not_proven", "priority": "not_proven", "timing": "not_proven"}
