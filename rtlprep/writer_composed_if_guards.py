"""Refine a short if chain with a named first guard and a composed second guard."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .non_selection_scalar_tree_candidates import binary_tree_model
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_if_chain_guards import expand


def projection(expr, resolve, raw):
    return binary_tree_model(expr, resolve, raw, min_operators=0 if expr.get("kind") == "NamedValue" else 2)


def audit_writer_composed_if(ast, index, contexts, previous):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and previous["scope"] == "observed_writer_short_scalar_if_chains", "writer_composed_if_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_composed_if_type_budget")
    writers = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    rows, counts = [], Counter()
    for item in previous["items"]:
        if "candidate" in item:
            continue
        row = {k: v for k, v in item.items() if k != "reason"}
        row["if_chain_refusal"] = item["reason"]
        a, b = [writers[item[key]] for key in ("early_ast_path", "later_ast_path")]
        try:
            require(a["instance"] == b["instance"], "writer_composed_if_instance_disagreement")
            controls = b["ancestry"]["controls"]
            require(not a["ancestry"]["controls"] and len(controls) == 3
                    and controls[0]["kind"] == "Case" and all(c["kind"] == "Conditional" for c in controls[1:]),
                    "writer_composed_if_requires_two_conditional_sites")
            first, second = [at(ast, c["condition_ast_path"]) for c in controls[1:]]
            require(first.get("kind") == "NamedValue" and second.get("kind") == "BinaryOp",
                    "writer_composed_if_requires_scalar_then_tree")
            model = expand(ast, a, b, item["target"], lambda node: resolver.resolve_exact(a["instance"], node),
                           raw, types, project=projection)
            matches = []
            for read in model["ordered_reads"]:
                matches.append([mask for mask, value in enumerate(read["output_by_input_mask"])
                                if int(value) == read["required_value"]])
            row["candidate"] = {**model, "match_masks_at_reads": matches}
        except Unsupported as exc:
            row["reason"] = str(exc)
            counts[row["reason"]] += 1
        rows.append(row)
    return {
        "scope": "observed_writer_composed_if_chains", "schema_version": 1,
        "items": rows, "qualified": len(rows) - sum(counts.values()), "unresolved": sum(counts.values()),
        "refusals_by_reason": dict(counts), "model_domain": "defined_binary_values_at_each_control_evaluation",
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
        "new_historical_edges": 0, "historical_graph_promoted": False,
    }
