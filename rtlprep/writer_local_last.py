"""Evaluate the last blocking write over a reconciled case-arm inventory."""
from itertools import combinations

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import enum_table
from .omitted_enum_mux_candidates import branch, enum_result
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_decode_dispatch import arm, dispatch, model_at, model_inputs
from .writer_pair_catalog import ORDERED
from .writer_process_inventory import lhs_storage, nodes


def read_value(model, values):
    index = sum(values[n] << i for i, n in enumerate(model_inputs(model)))
    return int(model["output_by_input_mask"][index])


def ordered_paths(paths, precedence):
    before = dict.fromkeys(paths, 0)
    for a, b in combinations(sorted(paths), 2):
        leader = precedence.get((a, b))
        require(leader in (a, b), "local_last_missing_conditional_order")
        before[b if leader == a else a] += 1
    result = sorted(paths, key=before.__getitem__)
    require([before[p] for p in result] == list(range(len(paths))), "local_last_inconsistent_order")
    return result


def enum_rhs(ast, path, selector, resolve, raw, types):
    node = at(ast, path)
    lhs, rhs = node["left"], node["right"]
    _, enum, decl = enum_result(ast, path, lhs["type"], rhs["type"], types)
    _, width, values = enum_table(enum)

    def atom(expr):
        signal = resolve(expr)
        if signal == selector:
            return {"selector": selector}
        return branch(expr, expr["type"], resolve, values, width)

    if rhs["kind"] == "ConditionalOp":
        require(len(rhs["conditions"]) == 1 and set(rhs["conditions"][0]) == {"expr"},
                "local_last_requires_one_mux_condition")
        return {"condition": model_at(ast, path + "/right/conditions/0/expr", resolve, raw),
                "true": atom(rhs["left"]), "false": atom(rhs["right"]), "enum_ast_path": decl}
    return {**atom(rhs), "enum_ast_path": decl}


def rhs_value(rhs, values, selector_value):
    selected = rhs["true" if read_value(rhs["condition"], values) else "false"] if "condition" in rhs else rhs
    return selector_value if "selector" in selected else selected["value"]


def read_models(ast, paths, sites, outer, resolve, raw):
    conditions, cases = {}, {}
    eligibility = {}
    for path in paths:
        choices = []
        for c in sites[path]["ancestry"]["controls"]:
            if c["ast_path"] == outer:
                continue
            if c["kind"] == "Conditional":
                point = c["condition_ast_path"]
                require(c["branch"] in ("ifTrue", "ifFalse"), "local_last_unknown_if_arm")
                if point not in conditions:
                    conditions[point] = model_at(ast, point, resolve, raw)
                choices.append({"condition": point, "value": int(c["branch"] == "ifTrue")})
            elif c["kind"] == "Case" and c["branch"] in ("items", "defaultCase"):
                point = c["ast_path"]
                if point not in cases:
                    cases[point] = dispatch(ast, point, resolve, raw)
                choices.append({"case": point, "item": c.get("item_index", -1)})
            else:
                raise Unsupported("local_last_unsupported_control")
        eligibility[path] = choices
    return conditions, cases, eligibility


def eligible(choices, values, conditions, cases):
    for control in choices:
        if "condition" in control:
            if read_value(conditions[control["condition"]], values) != control["value"]:
                return False
        else:
            label = arm([read_value(m, values) for m in cases[control["case"]]])
            require(label is not None, "local_last_multiple_true_case_labels")
            if label != control["item"]:
                return False
    return True


def evaluate_local_last(ast, index, contexts, inventory, pair_catalog, target, selector_value, probes, base):
    require(inventory["scope"] == "exact_direct_writes_in_single_combinational_process"
            and pair_catalog["scope"] == "observed_writer_pair_evidence_catalog"
            and contexts["scope"] == "enum_mux_targets_observed_direct_writers", "local_last_input_scope")
    scope, = [r for r in inventory["items"] if r["target"] == target and r["status"] == "reconciled"]
    group, = [r for r in contexts["targets"] if r["target"] == target]
    owner, = {r["instance"] for r in group["observed_direct_sites"]}
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    def resolve(expr):
        return resolver.resolve_exact(owner, expr)
    require(not types.truncated, "local_last_type_budget")
    branch_info, = [r for r in scope["case_writers"] if selector_value in r["selector_values"]]
    paths = [*scope["unguarded_prefix"], *branch_info["writers"]]
    sites = {r["ast_path"]: r for r in group["observed_direct_sites"]}
    selector, outer = scope["case"]["selector"], scope["case"]["case_ast_path"]
    conditions, cases, eligibility = read_models(ast, paths, sites, outer, resolve, raw)
    rhs = {p: enum_rhs(ast, p, selector, resolve, raw, types) for p in paths}
    models = [*conditions.values(), *(m for labels in cases.values() for m in labels),
              *(v["condition"] for v in rhs.values() if "condition" in v)]
    names = {name for model in models for name in model_inputs(model)}
    local_names = {n.rsplit(".", 1)[-1]: n for n in names}
    require(len(local_names) == len(names), "local_last_ambiguous_probe_name")
    item = outer + f"/items/{branch_info['item_index']}/stmt"
    branch_ast = at(ast, item)
    written = {n for _, node in nodes(branch_ast, item) if node.get("kind") == "Assignment"
               for n in lhs_storage(node["left"], resolve)}
    require(not ({selector, *names} & written), "local_last_writes_to_modeled_reads")
    precedence = {(r["first_ast_path"], r["second_ast_path"]): r["evidence_ast_path"]
                  for r in pair_catalog["items"] if r["target"] == target and r["relation"] == ORDERED}
    results = []
    for label, overrides in probes:
        requested = {**base, **overrides}
        require(requested.keys() <= local_names.keys() and set(requested.values()) <= {0, 1},
                "local_last_invalid_probe_values")
        values = {full: requested.get(short, 0) for short, full in local_names.items()}
        try:
            active = [p for p in paths if eligible(eligibility[p], values, conditions, cases)]
            sequence = ordered_paths(active, precedence)
            require(bool(sequence), "local_last_no_modeled_writer")
        except Unsupported as exc:
            results.append({"probe": label, "status": "outside_contract", "reason": str(exc)})
        else:
            results.append({"probe": label, "status": "modeled", "values": values,
                            "trace": [{"ast_path": p, "enum_value": rhs_value(rhs[p], values, selector_value)}
                                      for p in sequence]})
    return {"scope": "direct_blocking_last_writer_for_supplied_case_probes", "schema_version": 1,
            "model_domain": "fixed_binary_reads_and_one_hot_zero_when_case_evaluated",
            "case_ast_path": outer, "case_selector": selector, "selector_value": selector_value,
            "target": target, "direct_writer_count": len(paths), "eligibility": eligibility, "rhs_models": rhs,
            "conditions": conditions, "dispatches": cases, "items": results,
            "new_historical_edges": 0, "historical_graph_promoted": False,
            "cpu_reachability": "not_proven", "timing": "not_proven"}
