"""Isolate single-process scalar targets against the serialized assignment population."""
from collections import defaultdict

from .array_dependencies import Unsupported
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .process_census import clocked_sites
from .symbols import SignalResolver


def isolate(ast, report, index, flow, *, vectors=False):
    """Inputs must originate from the same trusted measurement. No path execution."""
    rows = snapshot(report)
    require(report["status"] == "passed", "incomplete_projection")
    catalog = instance_catalog(ast)
    resolver = SignalResolver(ast, index)
    declarations = defaultdict(list)
    uses = defaultdict(set)
    targets = {}
    hazards = set()
    parameters = {r["ast_path"] for r in rows.values() if r["family"] == "parameter"}
    integers = set()
    if vectors:
        for r in rows.values():
            if r["family"] == "variable" and not r["outside_reason"]:
                var = at(ast, r["ast_path"])
                if var.get("type") == "int" and type(var.get("addr")) is int:
                    integers.add((r["instance_ast_path"], f"{var['addr']} {var['name']}"))
    for key, row in rows.items():
        if row["outside_reason"] is not None:
            continue
        path = row["ast_path"]
        node = at(ast, path)
        owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
        if row["family"] == "variable":
            declarations[owner + "." + node["name"]].append((key, node))
        if row["family"] == "connection" and node["port"]["direction"] not in ("In", "Out"):
            hazards.add("alias_port")
        if (row["family"] == "call" and node.get("subroutine") != "$bits") or (row["family"] == "unary_operator"
                                      and node["op"] not in ("LogicalNot", "BitwiseNot", "BitwiseOr", "BitwiseAnd")):
            # A parameter initializer is elaboration-time only. Resolve loop
            # updates by declaration identity, never by the spelling of i.
            const = path.partition("/initializer/")[0] in parameters
            loop = (node.get("op") in ("Postincrement", "Postdecrement") and "/steps/" in path
                    and node["operand"].get("kind") == "NamedValue" and
                    (row["instance_ast_path"], node["operand"].get("symbol")) in integers)
            if not vectors or not (const or loop):
                hazards.add("possible_side_effect")
        if row["family"] != "assignment":
            continue
        lhs = node["left"]
        while lhs.get("kind") in ("ElementSelect", "RangeSelect"):
            lhs = lhs["value"]
        target = resolver.resolve_exact(owner, lhs)
        require(target is not None, "unresolved_assignment_target")
        targets[key] = target
        uses[target].add(key)
    for row in rows.values():
        if row["outside_reason"] != "serialized_output_port_adapter":
            continue
        expr = at(ast, row["ast_path"])["left"]
        parent = catalog[id(at(ast, row["instance_ast_path"]))][1]
        while expr.get("kind") in ("ElementSelect", "RangeSelect"):
            expr = expr["value"]
        signal = resolver.resolve_exact(parent, expr)
        require(signal is not None, "unresolved_output_driver")
        uses[signal].add(row["id"])
    by_target = defaultdict(list)
    for proc in clocked_sites(ast, report):
        for write in proc["writes"]:
            by_target[targets[write["id"]]].append((proc, write))
    result = []
    for target, pairs in sorted(by_target.items()):
        proc = pairs[0][0]
        keys = sorted(w["id"] for _, w in pairs)
        record = {"target": target, "writes": keys, "processes": sorted({p["id"] for p, _ in pairs}),
                  "status": "refused"}
        result.append(record)
        try:
            require(vectors or all(w["scalar_logic"] for _, w in pairs), "non_scalar_logic")
            require(not hazards, "possible_alias_or_side_effect")
            require(len(record["processes"]) == 1 and uses[target] == set(keys), "competing_writer")
            require(all(w["nba"] is True and w["lhs"] == "NamedValue" for _, w in pairs),
                    "not_whole_nonblocking")
            require(len(declarations[target]) == 1, "ambiguous_variable")
            decl_id, decl = declarations[target][0]
            require("initializer" not in decl, "unqualified_variable")
            if vectors:
                layout = integral_shape(decl["type"])
                require(layout and not layout[2] and decl["type"].startswith("logic[")
                        and 2 <= width(layout) <= 64, "outside_vector_layout")
                require(all(at(ast, w["path"])["left"]["type"] == decl["type"] for _, w in pairs),
                        "vector_declaration_mismatch")
            else:
                require(decl["type"] == "logic", "unqualified_variable")
            matches = [r for r in flow["items"] if r["target"] == target]
            require(len(matches) == 1 and matches[0]["coverage"] == "syntactic_paths_supported",
                    "unavailable_flow")
            item = matches[0]
            source = item["source"]
            require(source["line"] == proc["source"]["line"] and
                    source["file"] == at(ast, proc["path"])["source_file"], "process_source_mismatch")
            lines = [w["source"]["line"] for _, w in pairs]
            observed = {w["source"]["line"] for p in item["paths"] for w in p["writes_in_execution_order"]}
            require(len(set(lines)) == len(lines) and observed == set(lines), "writer_site_mismatch")
            record.update(status="isolated_assignment_population", declaration=decl_id,
                          events=[e["id"] for e in proc["events"]], flow_sha256=digest(item))
        except Unsupported as exc:
            record["reason"] = str(exc)
    return {"configuration_id": report["configuration_id"], "population": report["reference_population_sha256"],
            "scope": "serialized_assignments_and_output_adapters_only", "items": result}
