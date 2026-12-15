"""Conservative local for-loop syntax and bounded header domains, separate from v1."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .constant_indices import evaluate, scope_constants
from .instance_identity import instance_catalog
from .static_loops import MAX_ITERATIONS, Unsupported, block_link, declared_loop, local_blocks
from .symbols import SignalResolver


def require(condition, reason):
    if not condition:
        raise Unsupported(reason)


def header(loop, decl, constants):
    require(decl.get("kind") == "Variable" and decl.get("type") == "int"
            and decl.get("lifetime") == "Automatic" and loop.get("initializers") == [], "iterator_shape")
    token = f"{decl['addr']} {decl['name']}"
    start = evaluate(decl.get("initializer"), constants)
    stop = loop.get("stopExpr", {})
    steps = loop.get("steps", [])
    require(len(steps) == 1 and steps[0]["kind"] == "UnaryOp" and stop["kind"] == "BinaryOp",
            "loop_control")
    step = steps[0]
    left = stop["left"]
    if left["kind"] == "Conversion" and left["type"] == "int unsigned" and stop["op"] == "LessThan":
        left = left["operand"]
    for ref in (step["operand"], left):
        require(ref["kind"] == "NamedValue" and ref["type"] == "int" and ref["symbol"] == token,
                "iterator_identity")
    end = evaluate(stop["right"], constants)
    require(start is not None and end is not None, "unknown_bounds")
    if (stop["op"], step["op"]) == ("LessThan", "Postincrement"):
        values = range(start, end)
    elif (stop["op"], step["op"]) == ("GreaterThanEqual", "Postdecrement"):
        require(stop["right"]["type"] == "int", "unsigned_descent")
        values = range(start, end-1, -1)
    else:
        raise Unsupported("unsupported_direction")
    require(len(values) <= MAX_ITERATIONS, "loop_budget")
    return token, list(values)


def encode(expr, token, resolve, depth=0):
    require(depth < 12, "expression_depth")
    kind = expr["kind"]
    result = dict(kind=kind, type=expr["type"])
    if kind == "NamedValue":
        if expr["symbol"] == token:
            require(expr["type"] == "int", "iterator_type")
            result["iterator"] = True
        else:
            result["signal"] = resolve(expr)
            require(result["signal"], "unbound_signal")
    elif kind == "IntegerLiteral":
        result["value"] = expr["value"]
    else:
        keys = {"Conversion": ("operand",), "BinaryOp": ("left", "right"),
                "ElementSelect": ("value", "selector")}
        require(kind in keys, "unsupported_expression")
        if kind == "BinaryOp":
            result["operator"] = expr["op"]
        for key in keys[kind]:
            result[key] = encode(expr[key], token, resolve, depth+1)
    return result


def extract(ast, report, index):
    rows = snapshot(report)
    active = {id(at(ast, r["ast_path"])): k for k, r in rows.items() if not r["outside_reason"]}
    catalog, resolver = instance_catalog(ast), SignalResolver(ast, index)
    results = []
    for key, row in rows.items():
        if row["outside_reason"] or row["family"] != "procedural_loop":
            continue
        entry = dict(loop_id=key, scope="header_domain_and_body_syntax_only")
        results.append(entry)
        try:
            path = row["ast_path"]
            require(path.endswith("/body/list/1"), "not_local_for")
            parent = at(ast, path.removesuffix("/body/list/1"))
            instance = at(ast, row["instance_ast_path"])
            members = instance["body"]["members"]
            owner = catalog[id(instance)][0]
            block = local_blocks(members).get(block_link(parent.get("block")))
            require(block and parent.get("blockKind") == "Sequential", "block_identity")
            match = declared_loop(parent["body"], block)
            require(match, "iterator_binding")
            loop, decl = match
            token, values = header(loop, decl, scope_constants(members, instance_parameters=True))
            stmt = loop["body"]
            require(stmt.get("blockKind") == "Sequential", "nonsequential_body")
            stmt = stmt["body"]
            resolve = lambda node: resolver.resolve_exact(owner, node)
            guard = None
            if stmt["kind"] == "Conditional":
                tests = stmt["conditions"]
                require(len(tests) == 1 and set(tests[0]) == {"expr"} and "ifFalse" not in stmt
                        and stmt.get("check") == "None" and stmt["ifTrue"].get("blockKind") == "Sequential",
                        "guard_shape")
                guard = encode(tests[0]["expr"], token, resolve)
                stmt = stmt["ifTrue"]["body"]
            require(stmt["kind"] == "ExpressionStatement" and stmt["expr"]["kind"] == "Assignment",
                    "body_shape")
            write = stmt["expr"]
            require(write.get("isNonBlocking") is False and not write.get("op")
                    and not write.get("timingControl") and write["left"]["kind"] == "NamedValue"
                    and write["left"]["symbol"] != token, "not_plain_blocking")
            require(id(decl) in active and id(write) in active, "outside_reference")
            entry.update(iterator_id=active[id(decl)], assignment_id=active[id(write)],
                         iterator_name=decl["name"], iterator_type=decl["type"], indices=values,
                         guard=guard, target=encode(write["left"], token, resolve),
                         rhs=encode(write["right"], token, resolve), assignment_kind="blocking")
        except Unsupported as exc:
            entry["refusal"] = str(exc)
    return results
