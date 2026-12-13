"""Potential order of direct blocking writes in bounded procedural loops."""
from .capture_omissions import at
from .completeness_delta import snapshot
from .constant_indices import evaluate, scope_constants
from .function_dependencies import identity, link
from .instance_identity import instance_catalog
from .static_loops import (MAX_ITERATIONS, Unsupported, block_link, declared_loop,
                           local_blocks, single_assignment)
from .symbols import SignalResolver


def iterator_values(loop, decl, constants):
    """Only nonnegative int ranges with a provably terminating unit step."""
    key = identity(decl)
    if (not key or decl.get("kind") != "Variable" or decl.get("type") != "int"
            or decl.get("lifetime") != "Automatic" or loop.get("initializers") != []):
        raise Unsupported("iterator")
    start = evaluate(decl.get("initializer"), constants)
    stop = loop.get("stopExpr", {})
    end = evaluate(stop.get("right"), constants)
    steps = loop.get("steps", [])
    if start is None or end is None or len(steps) != 1 or stop.get("kind") != "BinaryOp":
        raise Unsupported("bounds")
    step, = steps
    lhs = stop.get("left", {})
    pair = stop.get("op"), step.get("op")
    if pair == ("LessThan", "Postincrement"):
        if lhs.get("kind") == "Conversion" and lhs.get("type") == "int unsigned":
            lhs = lhs["operand"]
        values = range(start, end)
    elif pair == ("GreaterThanEqual", "Postdecrement") and stop["right"]["type"] == "int":
        values = range(start, end-1, -1)
    else:
        raise Unsupported("direction_or_signedness")
    if step.get("kind") != "UnaryOp" or not 1 <= len(values) <= MAX_ITERATIONS:
        raise Unsupported("step_or_budget")
    for expr in (lhs, step["operand"]):
        if expr.get("kind") != "NamedValue" or expr.get("type") != "int" or link(expr["symbol"]) != key:
            raise Unsupported("iterator_identity")
    return list(values)


def loop_order(ast, row, loop_path, owner, resolver):
    """One unconditional default followed by one loop, no nested writers."""
    process = at(ast, row["ast_path"])
    body = process["body"]
    seq = body.get("body", {}).get("list", [])
    if (process["procedureKind"] != "AlwaysComb" or body.get("blockKind") != "Sequential"
            or len(seq) != 2 or seq[1].get("blockKind") != "Sequential"):
        raise Unsupported("process_shape")
    default = single_assignment(seq[0])
    members = at(ast, row["instance_ast_path"])["body"]["members"]
    block = local_blocks(members).get(block_link(seq[1].get("block")))
    pair = declared_loop(seq[1]["body"], block)
    if not pair or pair[0] is not at(ast, loop_path):
        raise Unsupported("unbound_loop")
    loop, decl = pair
    values = iterator_values(loop, decl, scope_constants(members, instance_parameters=True))
    stmt = loop["body"]
    if stmt.get("blockKind") != "Sequential" or stmt.get("block"):
        raise Unsupported("body")
    stmt = stmt["body"]
    guard = None
    if stmt["kind"] == "Conditional":
        if ("ifFalse" in stmt or stmt.get("check") != "None" or len(stmt["conditions"]) != 1
                or set(stmt["conditions"][0]) != {"expr"}):
            raise Unsupported("guard")
        guard = loop_path + "/body/body/conditions/0/expr"
        stmt = stmt["ifTrue"]
    write = single_assignment(stmt)
    target = resolver.resolve_exact(owner, default["left"])
    if not target or target != resolver.resolve_exact(owner, write["left"]):
        raise Unsupported("writer_identity")
    # Reject calls, side effects and unmodelled expressions in a loop body.
    def pure(expr):
        kind = expr["kind"]
        if kind == "NamedValue":
            if link(expr["symbol"]) != identity(decl) and not resolver.resolve_exact(owner, expr):
                raise Unsupported("unbound_operand")
        elif kind == "Conversion":
            pure(expr["operand"])
        elif kind == "ElementSelect":
            pure(expr["value"])
            pure(expr["selector"])
        elif kind == "BinaryOp" and expr["op"] in ("Equality", "Add"):
            pure(expr["left"])
            pure(expr["right"])
        elif kind not in ("IntegerLiteral", "UnbasedUnsizedIntegerLiteral"):
            raise Unsupported("unmodelled_effect")

    for expr in (default["right"], write["right"]):
        pure(expr)
    if guard:
        pure(at(ast, guard))
    return dict(target=target, iterator=list(identity(decl)), potential_order=values, guard=guard,
                default_line=default["source_line_start"], write_line=write["source_line_start"],
                scheduling="blocking", loop=loop_path)


def attach_orders(ast, report, index, result):
    rows = snapshot(report)
    resolver, owners = SignalResolver(ast, index), instance_catalog(ast)
    loops = {r["ast_path"] for r in rows.values() if r["family"] == "procedural_loop"}
    orders = {}
    for key, links in result["controls"].items():
        row = rows[key]
        if row["family"] != "process":
            continue
        owner = owners[id(at(ast, row["instance_ast_path"]))][0]
        for item in links:
            if item.get("projection") != "missing":
                continue
            write = rows[item["assignment"]]
            candidates = [p for p in loops if write["ast_path"].startswith(p+"/body/")]
            if len(candidates) != 1:
                continue
            try:
                order = loop_order(ast, row, candidates[0], owner, resolver)
            except Unsupported as exc:
                orders[key] = dict(refusal=str(exc))
                continue
            if at(ast, write["ast_path"])["source_line_start"] != order["write_line"] or key in orders:
                raise ValueError("ambiguous loop write")
            orders[key] = dict(assignment=item["assignment"], **order)
    result["orders"] = orders
