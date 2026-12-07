"""Necessary dispatch constraints for ordered writes in two adjacent statements."""
from collections import Counter
from itertools import product

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .non_selection_scalar_tree_candidates import binary_tree_model
from .symbols import SignalResolver
from .typed_layout import raw_layouts

PREMISES = ("defined_binary_values", "shared_input_values_fixed_within_invocation",
            "at_most_one_true_label_per_evaluated_case")
MAX_INPUTS = 16


def arm(labels):
    """None means the valuation is outside the one-hot-zero domain."""
    hits = [i for i, label in enumerate(labels) if label]
    return None if len(hits) > 1 else hits[0] if hits else -1


def model_at(ast, path, resolve, raw):
    return {"ast_path": path, **binary_tree_model(at(ast, path), resolve, raw, min_operators=0)}


def dispatch(ast, path, resolve, raw):
    node = at(ast, path)
    selector = node.get("expr", {})
    require(node.get("kind") == "Case" and node.get("condition") == "Normal"
            and selector.get("type") == "logic" and literal_leaf(selector)
            and constant_value(selector, 1)["constant"] == 1
            and node.get("defaultCase") is not None, "dispatch_requires_literal_one_and_default")
    require(1 <= len(node["items"]) <= MAX_INPUTS, "dispatch_label_budget")
    labels = []
    for i, item in enumerate(node["items"]):
        require(len(item["expressions"]) == 1, "dispatch_requires_single_expression_per_item")
        labels.append(model_at(ast, f"{path}/items/{i}/expressions/0", resolve, raw))
    return labels


def model_inputs(model):
    return [endpoint["signal"] for endpoint in model["inputs"]]


def projected_counts(selection, first, second):
    names = sorted({n for model in [selection, *first, *second] for n in model_inputs(model)})
    require(len(names) <= MAX_INPUTS, "dispatch_input_budget")
    compiled = [([names.index(n) for n in model_inputs(model)], model["output_by_input_mask"])
                for model in [selection, *first, *second]]
    transitions = Counter()
    for bits in product((0, 1), repeat=len(names)):
        labels = [table[sum(bits[i] << j for j, i in enumerate(indices))] == "1"
                  for indices, table in compiled]
        source = -2 if labels[0] else arm(labels[1:1 + len(first)])
        target = arm(labels[1 + len(first):])
        if source is not None and target is not None:
            transitions[source, target] += 1
    return names, transitions


def last_case(controls, prefix):
    cases = [c for c in controls if c["kind"] == "Case" and (c["ast_path"] == prefix
             or c["ast_path"].startswith(prefix + "/"))]
    require(len(cases) == 1, "dispatch_requires_one_nested_case")
    found = cases[0]
    require(found["branch"] in ("items", "defaultCase"), "dispatch_unresolved_case_arm")
    return found["ast_path"], found.get("item_index", -1)


def region_for(ast, a, b):
    x, y = a["ast_path"].split("/"), b["ast_path"].split("/")
    i = next((i for i, (l, r) in enumerate(zip(x, y)) if l != r), None)
    require(i is not None, "dispatch_requires_distinct_paths")
    require(x[i - 1] == "list" and x[i].isdecimal() and y[i].isdecimal()
            and int(x[i]) + 1 == int(y[i]), "dispatch_requires_adjacent_statements")
    parent, before, after = ("/".join(x[:i - 1]), "/".join(x[:i + 1]), "/".join(y[:i + 1]))
    ancestry = a["ancestry"], b["ancestry"]
    process = ancestry[0]["process_ast_path"]
    require(process == ancestry[1]["process_ast_path"] and at(ast, process).get("procedureKind") == "AlwaysComb"
            and parent.startswith(process + "/"), "dispatch_requires_one_combinational_process")
    illegal, step = at(ast, before), at(ast, after)
    require(illegal.get("kind") == step.get("kind") == "Conditional"
            and len(illegal["conditions"]) == 1 and set(illegal["conditions"][0]) == {"expr"}
            and illegal["conditions"][0]["expr"].get("kind") == "NamedValue",
            "dispatch_requires_named_first_if")
    return parent, before, after, process


def branches(a, b, before, after):
    selected = [c for c in a["ancestry"]["controls"] if c["ast_path"] == before]
    require(len(selected) == 1, "dispatch_unresolved_if_arm")
    early_if = selected[0]
    require(early_if["kind"] == "Conditional" and early_if["branch"] in ("ifTrue", "ifFalse"),
            "dispatch_unresolved_if_arm")
    late = last_case(b["ancestry"]["controls"], after)
    if early_if["branch"] == "ifTrue":
        return None, -2, *late
    early, index = last_case(a["ancestry"]["controls"], before + "/ifFalse")
    return early, index, *late


def elements(value):
    stack = [value]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            yield node
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)


def stable_input_receipts(ast, parent, process, selection, first, second, resolve):
    shared = ({n for model in [selection, *first] for n in model_inputs(model)}
              & {n for model in second for n in model_inputs(model)})
    port_scope = process.rsplit("/members/", 1)[0]
    members = at(ast, port_scope)["members"]
    ports = {}
    for i, member in enumerate(members):
        symbol = member.get("internalSymbol")
        if member.get("kind") == "Port" and member.get("direction") == "In" and isinstance(symbol, str):
            name = resolve({"kind": "NamedValue", "type": "logic", "symbol": symbol})
            if name in shared:
                require(name not in ports, "dispatch_ambiguous_shared_input")
                ports[name] = f"{port_scope}/members/{i}"
    require(shared == ports.keys(), "dispatch_shared_read_is_not_an_input_port")
    for node in elements(at(ast, parent)):
        require(node.get("kind") not in {"Call", "Timed", "Disable", "Return", "Wait", "ForkJoin"},
                "dispatch_opaque_intervening_statement")
        if node.get("kind") == "Assignment":
            lhs = node["left"]
            if lhs.get("kind") == "ElementSelect":
                lhs = lhs["value"]
            require(lhs.get("kind") == "NamedValue" and resolve(lhs) is not None,
                    "dispatch_opaque_write_target")
            require(resolve(lhs) not in shared, "dispatch_writes_shared_input")
    return ports


def audit_decode_dispatch(ast, index, contexts, catalog):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and catalog["scope"] == "observed_writer_pair_evidence_catalog", "dispatch_input_scope")
    resolver, raw = SignalResolver(ast, index), raw_layouts(index)
    writers = {site["ast_path"]: site for g in contexts["targets"] for site in g["observed_direct_sites"]}
    rows, models = [], {}
    for pair in catalog["items"]:
        if pair["semantic_status"] != "unresolved":
            continue
        a = pair["evidence_ast_path"]
        b = next(pair[k] for k in ("first_ast_path", "second_ast_path") if pair[k] != a)
        early, late = writers[a], writers[b]
        row = {"target": pair["target"], "early_ast_path": a, "later_ast_path": b}
        try:
            require(early["instance"] == late["instance"], "dispatch_instance_disagreement")
            parent, before, after, process = region_for(ast, early, late)
            first, a_arm, second, b_arm = branches(early, late, before, after)
            # Even an illegal-instruction path must use the same first dispatcher
            # model. Its labels are disregarded when the selector is true.
            if first is None:
                prefix = before + "/ifFalse"
                first = prefix if at(ast, prefix).get("kind") == "Case" else prefix + "/body"
            key = parent, first, second, early["instance"]
            if key not in models:
                def resolve(expr):
                    return resolver.resolve_exact(early["instance"], expr)
                selection = model_at(ast, before + "/conditions/0/expr", resolve, raw)
                left, right = [dispatch(ast, p, resolve, raw) for p in (first, second)]
                ports = stable_input_receipts(ast, parent, process, selection, left, right, resolve)
                inputs, counts = projected_counts(selection, left, right)
                models[key] = (len(models), counts, {"parent": parent, "first_case": first, "second_case": second,
                               "if_selector": selection, "first_labels": left, "second_labels": right,
                               "shared_ports": ports, "inputs": inputs})
            model, counts, _ = models[key]
            hits = counts[a_arm, b_arm]
            row.update(model=model, early_arm=a_arm, later_arm=b_arm, projection_valuations=hits,
                       status="incompatible_under_premises" if not hits else "still_open")
        except Unsupported as exc:
            row.update(status="outside_contract", reason=str(exc))
        rows.append(row)
    return {"schema_version": 1, "scope": "ordered_writer_dispatch_necessary_condition",
            "premises": list(PREMISES), "models": [m[2] for m in models.values()], "items": rows,
            "counts": dict(Counter(r["status"] for r in rows)), "priority": "not_proven",
            "cpu_reachability": "not_proven", "timing": "not_proven",
            "historical_graph_promoted": False, "new_historical_edges": 0}
