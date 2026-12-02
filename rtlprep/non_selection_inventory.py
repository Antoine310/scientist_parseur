"""Classify the PR102 non-selection population without interpreting the RHS."""

from collections import Counter

from .capture_audit import MAX_SITES, audit_capture
from .capture_omissions import at
from .consolidated_alu_candidates import digest


CLASSIFICATION = "no_selection_syntax_in_operands"
MAX_CONVERSIONS = 16


def describe_rhs(rhs, path):
    conversions = []
    while isinstance(rhs, dict) and rhs.get("kind") == "Conversion":
        if len(conversions) == MAX_CONVERSIONS:
            raise ValueError("non-selection conversion depth budget")
        if not isinstance(rhs.get("type"), str):
            raise ValueError("missing serialized conversion type")
        conversions.append({"ast_path": path, "serialized_type": rhs["type"]})
        rhs = rhs.get("operand")
        path += "/operand"
    if not isinstance(rhs, dict) or not isinstance(rhs.get("kind"), str) or not rhs["kind"]:
        raise ValueError("invalid non-selection RHS shape")
    return {
        "non_conversion_ast_path": path,
        "non_conversion_kind": rhs["kind"],
        "non_conversion_operator": rhs.get("op"),
        "conversions": conversions,
    }


def classify(ast, census):
    if not census["historical_replay_exact"] or not census["complete_within_scope"]:
        raise ValueError("non-selection inventory requires the complete historical replay")
    source = census["items"]
    if len(source) > MAX_SITES:
        raise ValueError("non-selection occurrence budget")
    selected = [r for r in source if r["classification"] == CLASSIFICATION]
    if len(selected) != census["counts"]["classification"].get(CLASSIFICATION, 0):
        raise ValueError("non-selection population disagreement")
    seen = set()
    items = []
    for row in selected:
        path = row["ast_path"]
        if (path in seen or row["historical_status"] != "selection_gate_negative"
                or row["flat_assignment_id"] is not None or row["selections"]
                or row["call_argument_selection"] is not False):
            raise ValueError("invalid non-selection source receipt")
        seen.add(path)
        node = at(ast, path)
        if (node.get("kind") != "Assignment" or node["left"].get("kind") != row["lhs_kind"]
                or node["right"].get("kind") != row["rhs_kind"]):
            raise ValueError("non-selection AST occurrence disagreement")
        items.append({
            "ast_path": path,
            "instance": row["instance"],
            "context": row["context"],
            "source": dict(row["source"]),
            "lhs_kind": row["lhs_kind"],
            "rhs_kind": row["rhs_kind"],
            "census_row_sha256": digest(row),
            **describe_rhs(node["right"], path + "/right"),
        })
    counts = {name: dict(Counter(r[name] for r in items))
              for name in ("context", "lhs_kind", "rhs_kind", "non_conversion_kind")}
    counts["conversion_depth"] = dict(Counter(str(len(r["conversions"])) for r in items))
    return {
        "schema_version": 1,
        "scope": CLASSIFICATION,
        "historical_graph_promoted": False,
        "functional_influence": "not_proven",
        "design_coverage": "not_measured",
        "items": items,
        "counts": {"sites": len(items), **counts},
    }


def audit_non_selection_inventory(ast, index, graph):
    census = audit_capture(ast, index, graph)
    return classify(ast, census), census
