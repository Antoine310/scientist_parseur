"""Conjoin recorded DECODE guards and projected dispatch choices."""
from collections import Counter

from .array_dependencies import Unsupported
from .dynamic_conversion_candidates import require
from .symbols import SignalResolver
from .typed_layout import raw_layouts
from .writer_decode_dispatch import model_at, model_inputs

MAX_INPUTS = 28
MAX_SEARCH_STEPS = 262144
PREMISES = ("defined_binary_values", "all_modeled_signal_values_fixed_at_recorded_reads",
            "at_most_one_true_label_per_evaluated_case")


def solve_controls(controls, names):
    """Count complete assignments and return one witness within the model."""
    require(len(names) <= MAX_INPUTS, "decode_guard_input_budget")
    constraints = []
    for model, required in controls:
        options = [tuple((mask >> i) & 1 for i in range(len(model["inputs"])))
                   for mask, value in enumerate(model["output_by_input_mask"]) if int(value) == required]
        constraints.append((model_inputs(model), options))
    constraints.sort(key=lambda c: len(c[1]))
    steps = 0

    def search(index, assigned):
        nonlocal steps
        if index == len(constraints):
            return 1 << (len(names) - len(assigned)), {n: assigned.get(n, 0) for n in names}
        signals, options = constraints[index]
        total, witness = 0, None
        missing = [n for n in signals if n not in assigned]
        for values in options:
            steps += 1
            require(steps <= MAX_SEARCH_STEPS, "decode_guard_search_budget")
            if any(n in assigned and assigned[n] != v for n, v in zip(signals, values)):
                continue
            assigned.update(zip(signals, values))
            count, assignment = search(index + 1, assigned)
            total += count
            if witness is None:
                witness = assignment
            for name in missing:
                assigned.pop(name)
        return total, witness

    return search(0, {})


def audit_decode_guards(ast, index, contexts, previous):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and previous["scope"] == "ordered_writer_dispatch_necessary_condition", "decode_guard_input_scope")
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    writers = {site["ast_path"]: site for g in contexts["targets"] for site in g["observed_direct_sites"]}
    rows, models = [], {}
    for pair in previous["items"]:
        early, late = [writers[pair[k]] for k in ("early_ast_path", "later_ast_path")]
        row = {k: pair[k] for k in ("target", "early_ast_path", "later_ast_path")}
        row["projection_status"] = pair["status"]
        if pair["status"] == "outside_contract":
            row.update(status="outside_contract", reason=pair["reason"])
            rows.append(row)
            continue
        model = previous["models"][pair["model"]]
        condition_paths = {}
        for writer in (early, late):
            for control in writer["ancestry"]["controls"]:
                if control["kind"] == "Conditional":
                    path = control["condition_ast_path"]
                    condition_paths[path, int(control["branch"] == "ifTrue")] = None
        try:
            def resolve(expr):
                return resolver.resolve_exact(early["instance"], expr)
            for path, _ in condition_paths:
                if path not in models:
                    models[path] = model_at(ast, path, resolve, raw)
            row["required_if_guards"] = [[path, value] for path, value in condition_paths]
            row["early_arm"] = early_arm = pair["early_arm"]
            row["later_arm"] = later_arm = pair["later_arm"]
            row["dispatch_model"] = pair["model"]
            row["outer_case_ast_path"] = early["ancestry"]["controls"][0]["ast_path"]
            require(early["ancestry"]["controls"][0] == late["ancestry"]["controls"][0],
                    "decode_guard_outer_case_disagreement")
            require((model["if_selector"]["ast_path"], int(early_arm == -2)) in condition_paths,
                    "decode_guard_initial_if_disagreement")
        except Unsupported as exc:
            row.update(status="outside_contract", reason=str(exc))
        rows.append(row)

    names = sorted({n for model in models.values() for n in model_inputs(model)}
                   | {n for m in previous["models"] for n in m["inputs"]})
    for row in rows:
        if row.get("status") == "outside_contract":
            continue
        model = previous["models"][row["dispatch_model"]]
        controls = [(models[path], required) for path, required in row["required_if_guards"]]
        if row["early_arm"] != -2:
            controls += [(m, int(i == row["early_arm"])) for i, m in enumerate(model["first_labels"])]
        controls += [(m, int(i == row["later_arm"])) for i, m in enumerate(model["second_labels"])]
        try:
            count, witness = solve_controls(controls, names)
            require(row["projection_status"] != "incompatible_under_premises" or not count,
                    "decode_guard_projection_disagreement")
        except Unsupported as exc:
            row.update(status="outside_contract", reason=str(exc))
        else:
            row.update(status="model_witness" if count else "incompatible_under_premises",
                       guard_valuations=count, witness=witness)
    return {
        "scope": "ordered_writer_composed_decode_guards", "schema_version": 1,
        "premises": list(PREMISES), "items": rows, "if_models": models, "input_axes": names,
        "counts": dict(Counter(r["status"] for r in rows)), "priority": "not_proven",
        "cpu_reachability": "not_proven", "timing": "not_proven",
        "historical_graph_promoted": False, "new_historical_edges": 0,
    }
