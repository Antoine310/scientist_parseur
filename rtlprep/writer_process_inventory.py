"""Enumerate exact direct target writes in a bounded statement-only process."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .symbols import SignalResolver
from .typed_layout import Types, raw_layouts
from .writer_case_guards import PREFIX_KINDS, binary_case, statement_index


SCOPE = "exact_direct_writes_in_single_combinational_process"
MAX_NODES = 32768
PROCESS_KINDS = PREFIX_KINDS | {"ProceduralBlock", "Case", "Concatenation", "Empty"}


def nodes(root, root_path):
    todo = [(root_path, root)]
    count = 0
    while todo:
        path, node = todo.pop()
        count += 1
        require(count <= MAX_NODES, "writer_process_ast_budget")
        if isinstance(node, dict):
            yield path, node
            todo.extend((path + "/" + key.replace("~", "~0").replace("/", "~1"), value)
                        for key, value in reversed(tuple(node.items())) if isinstance(value, (dict, list)))
        elif isinstance(node, list):
            todo.extend((f"{path}/{i}", node[i]) for i in reversed(range(len(node)))
                        if isinstance(node[i], (dict, list)))


def lhs_storage(node, resolve):
    kind = node.get("kind")
    if kind == "NamedValue":
        signal = resolve(node)
        require(signal is not None, "writer_process_unresolved_lhs")
        return [signal]
    if kind in ("ElementSelect", "RangeSelect"):
        return lhs_storage(node["value"], resolve)
    if kind == "Concatenation":
        return [name for operand in node["operands"] for name in lhs_storage(operand, resolve)]
    raise Unsupported("writer_process_unsupported_lhs")


def scan(process, path, target, resolve):
    hits, total = [], 0
    for p, node in nodes(process, path):
        k = node.get("kind")
        require(k is None or k in PROCESS_KINDS, "writer_process_unsupported_ast")
        if k == "Block":
            require(node.get("blockKind") == "Sequential", "writer_process_requires_sequential_blocks")
        if k == "Assignment":
            total += 1
            require(node.get("isNonBlocking") is False and node.get("timingControl") is None
                    and node.get("op") is None, "writer_process_requires_plain_blocking_assignments")
            if target in lhs_storage(node["left"], resolve):
                require(node["left"].get("kind") == "NamedValue", "writer_process_partial_target_write")
                hits.append(p)
    return hits, total


def classify(ast, group, resolve, raw, types):
    target = group["target"]
    writers = {site["ast_path"]: site for site in group["observed_direct_sites"]}
    require(bool(writers) and all("ancestry" in row for row in writers.values()),
            "writer_process_requires_known_ancestry")
    roots = {r["ancestry"]["process_ast_path"] for r in writers.values()}
    require(len(roots) == 1, "writer_process_requires_one_process")
    root, = roots
    process = at(ast, root)
    require(process.get("procedureKind") == "AlwaysComb", "writer_process_requires_always_comb")
    observed, total = scan(process, root, target, resolve)
    require(set(observed) == writers.keys(), "writer_process_raw_census_disagreement")
    body = root + "/body"
    node = at(ast, body)
    require(node.get("kind") == "Block" and node.get("blockKind") == "Sequential"
            and node["body"].get("kind") in ("List", "StatementList"), "writer_process_requires_top_statement_list")
    prefix = body + "/body/list/"
    outer_cases = {r["ancestry"]["controls"][0]["ast_path"] for r in writers.values() if r["ancestry"]["controls"]}
    require(len(outer_cases) == 1, "writer_process_requires_single_outer_dispatch")
    case, = outer_cases
    case_i = statement_index(case, prefix)
    case_model = binary_case(ast, case, resolve, raw, types)
    before, by_group = [], {}
    for p in observed:
        r = writers[p]
        ancestry = r["ancestry"]["controls"]
        if not ancestry:
            require(statement_index(p, prefix, "/expr") < case_i, "writer_process_direct_write_not_before_dispatch")
            before.append(p)
            continue
        top = ancestry[0]
        require(top["kind"] == "Case" and top["ast_path"] == case and top["branch"] in ("items", "defaultCase"),
                "writer_process_unresolved_dispatch_arm")
        item = top.get("item_index")
        by_group.setdefault(item, []).append(p)
    buckets = [{"item_index": item, "selector_values": case_model["default_values"] if item is None
                else [label["value"] for label in case_model["labels_by_item"][item]], "writers": paths}
               for item, paths in by_group.items()]
    return {"target": target, "process_ast_path": root, "case": case_model, "process_assignments": total,
            "direct_writer_count": len(observed), "unguarded_prefix": before, "case_writers": buckets}


def audit_writer_process_inventory(ast, index, contexts):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers", "writer_process_input_scope")
    resolver, raw, types = SignalResolver(ast, index), raw_layouts(index), Types(ast)
    require(not types.truncated, "writer_process_type_budget")
    rows = []
    for group in contexts["targets"]:
        try:
            instances = {r["instance"] for r in group["observed_direct_sites"]}
            require(len(instances) == 1, "writer_process_ambiguous_instance")
            owner, = instances
            candidate = classify(ast, group, lambda e: resolver.resolve_exact(owner, e), raw, types)
        except Unsupported as exc:
            rows.append({"target": group["target"], "status": "outside_contract", "reason": str(exc)})
        else:
            rows.append({"status": "reconciled", **candidate})
    return {"scope": SCOPE, "schema_version": 1, "items": rows,
            "counts": dict(Counter(r["status"] for r in rows)),
            "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
            "historical_graph_promoted": False, "new_historical_edges": 0}
