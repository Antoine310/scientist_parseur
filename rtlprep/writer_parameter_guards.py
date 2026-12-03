"""Find locally impossible ordered writer pairs using exact instance parameters."""
from collections import Counter

from .array_dependencies import Unsupported
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .parameter_mux_candidates import PARAM_TYPE, WORD, inventory, parameter_chain
from .state_conversion_candidates import corroborate, literal_bits
from .symbols import SignalResolver


def binding_path(ast, instance, declaration):
    pointer = "/design"
    for component in instance.split("."):
        members = at(ast, pointer)["members"]
        matches = [i for i, member in enumerate(members)
                   if member.get("kind") == "Instance" and member.get("name") == component]
        require(len(matches) == 1, "ambiguous_writer_parameter_scope")
        pointer += f"/members/{matches[0]}/body"
    matches = [i for i, member in enumerate(at(ast, pointer)["members"]) if member is declaration]
    require(len(matches) == 1, "ambiguous_writer_parameter_declaration")
    return pointer + f"/members/{matches[0]}"


def exact_parameter_guard(ast, expr, owner, resolve, inv):
    kind, op = expr.get("kind"), expr.get("op")
    if kind == "NamedValue" and expr.get("type") == PARAM_TYPE:
        ref, equality = expr, None
    elif kind == "BinaryOp" and op in ("Equality", "Inequality") and expr.get("type") == "logic":
        left, right = expr["left"], expr["right"]
        require(left.get("kind") == right.get("kind") == "Conversion"
                and left.get("type") == right.get("type") == WORD, "unsupported_writer_parameter_comparison")
        ref, lit = left["operand"], right["operand"]
        require(lit.get("kind") == "IntegerLiteral" and lit.get("type") == "bit[0:0]",
                "unsupported_writer_parameter_literal")
        bits = literal_bits(lit.get("value"), 1, "bit")
        corroborate(lit, 1, "bit", bits)
        corroborate(right, 32, "logic", bits + ["0"] * 31)
        equality = int(bits[0])
    else:
        raise Unsupported("unsupported_writer_parameter_guard")
    value, bindings = parameter_chain(ref, owner, resolve, inv)
    if equality is None:
        verdict = value
    else:
        corroborate(left, 32, "logic", [str(value)] + ["0"] * 31)
        verdict = int((value == equality) == (op == "Equality"))
        corroborate(expr, 1, "logic", [str(verdict)])
    declarations, current = [], ref
    for binding in bindings:
        address = current["symbol"].split(" ", 1)[0]
        scope, declaration = inv[1][address]
        path = binding_path(ast, scope, declaration)
        declarations.append({**binding, "declaration_ast_path": path,
                             "initializer_ast_path": path + "/initializer"})
        current = declaration["initializer"]
    return {"guard_value": verdict, "parameter_value": value, "comparison_literal": equality,
            "comparison_operator": op, "bindings": declarations}


def audit_writer_parameter_guards(ast, index, contexts, previous):
    require(contexts["scope"] == "enum_mux_targets_observed_direct_writers"
            and previous["scope"] == "observed_writer_binary_nested_if_guards", "writer_parameter_input_scope")
    resolver = SignalResolver(ast, index)
    inv = inventory(ast)
    writers = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    rows, guards, totals = [], {}, Counter()
    for item in previous["items"]:
        if "candidate" in item:
            continue
        row = {k: v for k, v in item.items() if k != "reason"}
        row["nested_if_refusal"] = item["reason"]
        blockers, refusals = [], []
        for side in ("early", "later"):
            writer = writers[item[side + "_ast_path"]]
            for control in writer["ancestry"]["controls"]:
                if control["kind"] != "Conditional":
                    continue
                path = control["condition_ast_path"]
                expr = at(ast, path)
                if "constant" not in expr:
                    continue
                require(control["branch"] in ("ifTrue", "ifFalse"), "writer_parameter_if_arm")
                if path not in guards:
                    try:
                        guards[path] = exact_parameter_guard(ast, expr, writer["instance"],
                                                            resolver.resolve_exact, inv)
                    except Unsupported as exc:
                        guards[path] = {"reason": str(exc)}
                proof = guards[path]
                evidence = {"writer": side, "condition_ast_path": path, "branch": control["branch"]}
                if "reason" in proof:
                    refusals.append(evidence)
                elif proof["guard_value"] != int(control["branch"] == "ifTrue"):
                    blockers.append(evidence)
        row["guard_refusals"] = refusals
        row["blockers"] = blockers
        row["status"] = "excluded_for_exact_elaboration" if blockers else "unresolved"
        totals[row["status"]] += 1
        rows.append(row)
    return {
        "scope": "observed_writer_instance_parameter_guards", "schema_version": 1,
        "items": rows, "guards": guards, "counts": dict(totals),
        "new_historical_edges": 0, "historical_graph_promoted": False,
        "cpu_reachability": "not_proven", "priority": "not_proven", "timing": "not_proven",
    }
