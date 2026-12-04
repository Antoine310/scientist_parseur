"""Bind a nominal FSM input and output to a simple clock/reset NBA process."""
from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .enum_conversion_candidates import enum_table
from .non_selection_arithmetic_candidates import constant_value, literal_leaf
from .omitted_enum_mux_candidates import branch, enum_result
from .symbols import SignalResolver
from .typed_layout import Types
from .writer_nested_if_guards import direct_statements
from .writer_process_inventory import lhs_storage, nodes


def read_event(node, path, resolve):
    require(node.get("kind") == "SignalEvent" and node.get("edge") in ("PosEdge", "NegEdge")
            and node.get("iffCond") is None, "controller_nba_requires_unqualified_edge")
    e = node["expr"]
    signal = resolve(e)
    require(e.get("kind") == "NamedValue" and e.get("type") == "logic" and signal is not None,
            "controller_nba_requires_simple_event_signal")
    return {"edge": node["edge"], "signal": signal, "ast_path": path + "/expr"}


def reset_input(expr, resolve):
    require(expr.get("kind") == "BinaryOp" and expr.get("op") == "Equality"
            and expr.get("type") == "logic", "controller_nba_requires_reset_equality")
    a, b = expr["left"], expr["right"]
    require(a.get("kind") == "NamedValue" and a.get("type") == b.get("type") == "logic"
            and literal_leaf(b) and constant_value(b, 1)["constant"] == 0,
            "controller_nba_requires_active_low_reset")
    name = resolve(a)
    require(name is not None, "controller_nba_unresolved_reset")
    return name


def candidate(ast, scope, resolve, types):
    target, current = scope["target"], scope["case"]["selector"]
    owner = scope["process_ast_path"].rsplit("/members/", 1)[0]
    matches = []
    for i, member in enumerate(at(ast, owner)["members"]):
        if member.get("kind") != "ProceduralBlock":
            continue
        p = f"{owner}/members/{i}"
        target_sites = []
        for where, node in nodes(member, p):
            if node.get("kind") == "Assignment" and any(n.get("kind") == "NamedValue" and resolve(n) == current
                                                       for _, n in nodes(node["left"], where + "/left")):
                if current in lhs_storage(node["left"], resolve):
                    target_sites.append(where)
        if target_sites:
            matches.append((p, target_sites))
    require(len(matches) == 1, "controller_nba_requires_one_direct_process")
    root, writes = matches[0]
    process = at(ast, root)
    timed = process["body"]
    require(process.get("procedureKind") == "AlwaysFF" and timed["kind"] == "Timed"
            and timed["timing"]["kind"] == "EventList" and len(timed["timing"]["events"]) == 2,
            "controller_nba_requires_clock_and_reset_events")
    events = [read_event(e, f"{root}/body/timing/events/{i}", resolve)
              for i, e in enumerate(timed["timing"]["events"])]
    require({e["edge"] for e in events} == {"PosEdge", "NegEdge"}
            and len({e["signal"] for e in events}) == 2, "controller_nba_requires_rising_clock_and_falling_reset")
    statements = direct_statements(ast, root + "/body/stmt")
    require(len(statements) == 1, "controller_nba_requires_one_reset_conditional")
    guard_path, guard = statements[0]
    require(guard.get("kind") == "Conditional" and len(guard["conditions"]) == 1
            and set(guard["conditions"][0]) == {"expr"}, "controller_nba_requires_simple_reset_condition")
    reset_path = guard_path + "/conditions/0/expr"
    reset = reset_input(at(ast, reset_path), resolve)
    require(reset == next(e["signal"] for e in events if e["edge"] == "NegEdge"),
            "controller_nba_reset_guard_event_disagreement")
    results = []
    for k in ("ifTrue", "ifFalse"):
        path = guard_path + "/" + k
        statements = direct_statements(ast, path)
        for _, stmt in statements:
            require(stmt.get("kind") == "ExpressionStatement" and stmt["expr"].get("kind") == "Assignment"
                    and stmt["expr"].get("isNonBlocking") is True
                    and stmt["expr"].get("timingControl") is None and stmt["expr"].get("op") is None,
                    "controller_nba_requires_plain_nba_arms")
        sites = [p for p, statement in statements if resolve(statement["expr"]["left"]) == current]
        require(len(sites) == 1 and sites[0] + "/expr" in writes, "controller_nba_requires_one_full_write_per_arm")
        results.append(sites[0] + "/expr")
    require(set(results) == set(writes), "controller_nba_extra_target_writes")
    reset_write, sample_write = results
    reset_assign, sample_assign = [at(ast, p) for p in results]
    lhs_type = sample_assign["left"]["type"]
    require(lhs_type == reset_assign["left"]["type"] and resolve(sample_assign["right"]) == target,
            "controller_nba_sample_source_disagreement")
    _, definition, decl = enum_result(ast, reset_write, lhs_type, reset_assign["right"]["type"], types)
    _, sample_definition, _ = enum_result(ast, sample_write, lhs_type, sample_assign["right"]["type"], types)
    require(definition is sample_definition, "controller_nba_enum_disagreement")
    _, width, values = enum_table(definition)
    reset_value = branch(reset_assign["right"], reset_assign["right"]["type"], resolve, values, width)
    return {"target": current, "sampled_source": target, "process_ast_path": root, "events": events,
            "reset_condition_ast_path": reset_path, "reset_assignment_ast_path": reset_write,
            "sample_assignment_ast_path": sample_write, "enum_ast_path": decl, "width": width,
            "reset_value": reset_value, "sampling": "rhs_before_nba_update",
            "model_domain": "defined_binary_inputs_and_isolated_source_events"}


def audit_controller_nba(ast, index, inventory):
    require(inventory["scope"] == "exact_direct_writes_in_single_combinational_process", "controller_nba_input_scope")
    resolver, types = SignalResolver(ast, index), Types(ast)
    require(not types.truncated, "controller_nba_type_budget")
    items = []
    for scope in inventory["items"]:
        if scope["status"] != "reconciled":
            continue
        signal = scope["target"]
        instance = signal.rsplit(".", 1)[0]
        try:
            result = candidate(ast, scope, lambda e: resolver.resolve_exact(instance, e), types)
        except Unsupported as exc:
            items.append({"anchor": signal, "status": "outside_contract", "reason": str(exc)})
        else:
            items.append({"anchor": signal, "status": "modeled", **result})
    return {"schema_version": 1, "scope": "local_fsm_register_clock_reset_and_nba",
            "items": items, "cpu_reachability": "not_proven", "physical_timing": "not_proven",
            "historical_graph_promoted": False, "new_historical_edges": 0}
