"""Structural separation or statement order for pairs of observed writer sites."""
from collections import Counter
import itertools

from .capture_omissions import at


MAX_PAIRS = 8192


def classify_pair(ast, first, second):
    left, right = first.get("ancestry"), second.get("ancestry")
    if left is None or right is None:
        return "syntax_order_unresolved", None
    if left["process_ast_path"] != right["process_ast_path"]:
        return "different_process", None

    def control_arms(context):
        return {r["ast_path"]: (r["kind"], r["branch"], r.get("item_index")) for r in context["controls"]}

    a, b = map(control_arms, (left, right))
    for path in sorted(a.keys() & b.keys()):
        if a[path] != b[path]:
            return "different_branches_of_same_construct", path

    a_path, b_path = first["ast_path"], second["ast_path"]
    a_parts, b_parts = a_path.split("/"), b_path.split("/")
    split = next((i for i, pair in enumerate(zip(a_parts, b_parts)) if pair[0] != pair[1]), None)
    if split is not None and split > 0 and a_parts[split - 1] == "list":
        parent = at(ast, "/".join(a_parts[:split - 1]))
        left_i, right_i = a_parts[split], b_parts[split]
        if parent.get("kind") in ("List", "StatementList") and left_i.isdecimal() and right_i.isdecimal():
            return "ordered_statement_list_if_both_execute", a_path if int(left_i) < int(right_i) else b_path
    return "syntax_order_unresolved", None


def audit_writer_pairs(ast, context_report):
    if (context_report.get("scope") != "enum_mux_targets_observed_direct_writers"
            or context_report.get("historical_graph_promoted") is not False):
        raise ValueError("invalid writer context")
    groups, total = [], 0
    for target in context_report["targets"]:
        writers = sorted(target["observed_direct_sites"], key=lambda row: row["ast_path"])
        if len({r["ast_path"] for r in writers}) != len(writers):
            raise ValueError("duplicate writer occurrence")
        total += len(writers) * (len(writers) - 1) // 2
        if total > MAX_PAIRS:
            raise ValueError("writer pair budget")
        pairs, counts = [], Counter()
        for first, second in itertools.combinations(writers, 2):
            relation, evidence = classify_pair(ast, first, second)
            pairs.append({"first_ast_path": first["ast_path"], "second_ast_path": second["ast_path"],
                          "relation": relation, "evidence_ast_path": evidence})
            counts[relation] += 1
        groups.append({"target": target["target"], "writer_count": len(writers),
                       "counts": dict(counts), "pairs": pairs})
    return {"schema_version": 1, "scope": "observed_writer_pair_syntax",
            "targets": groups, "pair_count": total, "historical_graph_promoted": False,
            "new_historical_edges": 0, "writer_completeness": "not_proven",
            "guard_feasibility": "not_proven", "priority": "not_proven", "timing": "not_proven"}
