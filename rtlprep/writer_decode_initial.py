"""Model paths after an unconditional initial writer in the DECODE census."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_case_guards import binary_case
from .writer_decode_dispatch import model_at
from .writer_decode_guards import PREMISES, solve_controls
from .writer_nested_if_guards import direct_statements, position


def label_constraints(models, arm):
    return [(label, int(i == arm)) for i, label in enumerate(models)]


def candidate(ast, early, later, target, region, resolve, raw, types, names):
    first, second = early["ancestry"], later["ancestry"]
    process = first["process_ast_path"]
    controls = second["controls"]
    require(not first["controls"] and second["process_ast_path"] == process
            and at(ast, process).get("procedureKind") == "AlwaysComb"
            and controls and controls[0]["kind"] == "Case" and controls[0]["branch"] == "items",
            "decode_initial_writer_requires_unconditional_prefix")
    outer = controls[0]
    top = direct_statements(ast, process + "/body")
    early_index = position(top[:position(top, outer["ast_path"])], early["ast_path"].removesuffix("/expr"))
    for site in (early, later):
        assignment = at(ast, site["ast_path"])
        require(assignment.get("kind") == "Assignment" and assignment.get("isNonBlocking") is False
                and resolve(assignment["left"]) == target, "decode_initial_writer_target_disagreement")
    outer_model = binary_case(ast, outer["ast_path"], resolve, raw, types)
    labels = outer_model["labels_by_item"][outer["item_index"]]
    require(len(labels) == 1, "decode_initial_requires_one_outer_label")
    conditions, nested = [], []
    for c in controls[1:]:
        if c["kind"] == "Conditional":
            require(c["branch"] in ("ifTrue", "ifFalse"), "decode_initial_requires_known_if_arm")
            conditions.append((model_at(ast, c["condition_ast_path"], resolve, raw), int(c["branch"] == "ifTrue")))
        elif c["kind"] == "Case" and c["branch"] in ("items", "defaultCase"):
            nested.append((c["ast_path"], c.get("item_index", -1)))
        else:
            raise Unsupported("decode_initial_requires_supported_controls")
    require(len(nested) <= 1, "decode_initial_requires_at_most_one_dispatch_ancestor")
    alternatives = [[]]
    if nested:
        (path, arm), = nested
        if path == region["first_case"]:
            conditions += label_constraints(region["first_labels"], arm)
        elif path == region["second_case"]:
            conditions += label_constraints(region["second_labels"], arm)
            # If it was evaluated, the preceding case obeys the same premise.
            # The bypass and each earlier arm define disjoint alternatives.
            alternatives = [[(region["if_selector"], 1)]]
            alternatives += [[(region["if_selector"], 0), *label_constraints(region["first_labels"], i)]
                             for i in range(-1, len(region["first_labels"]))]
        else:
            raise Unsupported("decode_initial_unlinked_dispatch")
    total, witness = 0, None
    for extra in alternatives:
        count, values = solve_controls(conditions + extra, names)
        total += count
        if witness is None:
            witness = values
    return {"guard_valuations": total, "witness": witness, "outer_case_ast_path": outer["ast_path"],
            "outer_label": labels[0], "early_statement_ast_path": top[early_index][0],
            "required_guards": [{"ast_path": model["ast_path"], "value": v} for model, v in conditions],
            "preceding_dispatch_alternatives": len(alternatives)}


def audit_decode_initial(ast, index, contexts, dispatch, guards):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and dispatch["scope"] == "ordered_writer_dispatch_necessary_condition"
            and guards["scope"] == "ordered_writer_composed_decode_guards", "decode_initial_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "decode_initial_type_budget")
    writers = {site["ast_path"]: site for g in contexts["targets"] for site in g["observed_direct_sites"]}
    rows = []
    for prior in guards["items"]:
        if prior["status"] != "outside_contract":
            continue
        row = {k: prior[k] for k in ("target", "early_ast_path", "later_ast_path")}
        early, late = [writers[prior[k]] for k in ("early_ast_path", "later_ast_path")]
        try:
            require(early["instance"] == late["instance"], "decode_initial_instance_disagreement")
            region, = dispatch["models"]
            def resolve(expr):
                return resolver.resolve_exact(early["instance"], expr)
            result = candidate(ast, early, late, row["target"], region, resolve, raw, types, guards["input_axes"])
        except Unsupported as exc:
            row.update(status="outside_contract", reason=str(exc))
        else:
            row.update(status="model_witness" if result["guard_valuations"] else "incompatible_under_premises", **result)
        rows.append(row)
    return {
        "scope": "ordered_writer_decode_initial_conditions", "schema_version": 1,
        "premises": [*PREMISES, "guards_modeled_up_to_later_write_only"],
        "items": rows, "counts": dict(Counter(r["status"] for r in rows)),
        "priority": "not_proven", "timing": "not_proven", "cpu_reachability": "not_proven",
        "historical_graph_promoted": False, "new_historical_edges": 0,
    }
