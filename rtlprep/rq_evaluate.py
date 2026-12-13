"""Small binary expression evaluator, separate from runtime observations."""
from .bit_widths import integral_shape, width
from .capture_omissions import at
from .dynamic_conversion_candidates import require
from .function_dependencies import identity, link
from .rq_case_domain import scalar_enum
from .rq_enrichment import binary_origins, type_record
from .rq_indices import declaration
from .rq_residual import word


def shape(raw, types):
    if not integral_shape(raw):
        require(not types.truncated, "types_truncated")
        raw = types.resolve(raw)
    layout = integral_shape(raw)
    require(layout and width(layout) <= 64, "unsupported_integral")
    return raw, width(layout), layout[2]


def call_target(ast, node, declared):
    token = link(node["subroutine"])
    require(token and len(declared.get(token[0], [])) == 1, "call_identity")
    path, = declared[token[0]]
    decl = at(ast, path)
    require(identity(decl) == token and decl["kind"] == "Subroutine"
            and decl["subroutineKind"] == "Function" and decl["returnType"] == node["type"]
            and len(decl["arguments"]) == len(node["arguments"]), "call_decl")
    return path


def calculate(ast, node, declared, types, inputs, depth=0, budget=None):
    """Unsigned nonnegative operand domain. Compare folded tags only after evaluation."""
    if budget is None:
        budget = [128]
    budget[0] -= 1
    require(depth <= 16 and budget[0] >= 0, "expression_budget")
    raw, bits, signed = shape(node["type"], types)

    def visit(child):
        return calculate(ast, child, declared, types, inputs, depth+1, budget)

    kind = node["kind"]
    if kind == "NamedValue":
        path, decl = declaration(ast, node, declared)
        if decl["kind"] == "Parameter":
            value = int(word(decl["value"], raw)[1], 16)
        else:
            require(path in inputs, "unbound_input")
            value = inputs[path]
    elif kind == "IntegerLiteral":
        value = int(word(node["value"], raw)[1], 16)
    elif kind == "Conversion":
        operand = node["operand"]
        src = shape(operand["type"], types)[0]
        mapping = binary_origins(dict(source=type_record(src), destination=type_record(raw)))
        require("lsb_first" in mapping, "unqualified_cast")
        x = visit(operand)
        value = sum(((x >> i) & 1) << j for j, i in enumerate(mapping["lsb_first"]) if i is not None)
    elif kind == "BinaryOp":
        left, right = node["left"], node["right"]
        x, y = visit(left), visit(right)
        op = node["op"]
        require(op in ("Add", "Subtract", "Equality", "LessThan", "GreaterThan", "GreaterThanEqual"),
                "unsupported_operator")
        value = {"Add": x+y, "Subtract": x-y, "Equality": int(x == y),
                 "LessThan": int(x < y), "GreaterThan": int(x > y), "GreaterThanEqual": int(x >= y)}[op]
        if op in ("Add", "Subtract"):
            require(not signed and all(shape(v["type"], types)[1] == bits for v in (left, right)), "arithmetic_type")
            value %= 1 << bits
    elif kind == "ElementSelect":
        base = node["value"]
        layout = integral_shape(base["type"])
        index = visit(node["selector"])
        require(layout and bits == 1 and layout[1] <= index <= layout[0], "select")
        value = (visit(base) >> (index-layout[1])) & 1
    elif kind == "Concatenation":
        value = used = 0
        for part in node["operands"]:
            size = shape(part["type"], types)[1]
            used += size
            require(used <= bits, "concat_width")
            value = (value << size) | visit(part)
        require(used == bits, "concat_width")
    elif kind == "Replication":
        count, part = visit(node["count"]), node["concat"]
        size, atom = shape(part["type"], types)[1], visit(part)
        require(count*size == bits, "replication_width")
        value = sum(atom << (j*size) for j in range(count))
    elif kind == "Call":
        require(len(node["arguments"]) == 1, "arity")
        arg, = node["arguments"]
        if node["subroutine"] == "$bits":
            require(arg["kind"] == "DataType", "bits_argument")
            value = shape(arg["type"], types)[1]
        else:
            require(node["subroutine"] == "$clog2", "non_builtin")
            x = visit(arg)
            require(x > 0, "clog2_argument")
            value = (x-1).bit_length()
    else:
        require(False, "expression_shape")
    require(type(value) is int and 0 <= value < 1 << (bits-int(signed)), "outside_nonnegative_domain")
    if "constant" in node:
        require(int(word(node["constant"], raw)[1], 16) == value, "fold_mismatch")
    return value


def folded(ast, path, instance, declared, types):
    node = at(ast, path)
    if node["kind"] == "TypeAlias":
        token = f'{node["addr"]} {at(ast, instance)["body"]["name"]}.{node["name"]}'
        enum = scalar_enum(ast, instance, token, declared)
        require(enum["alias"] == path, "alias_identity")
        return dict(evidence="enum_alias", **enum)
    if node["kind"] == "Call" and not node["subroutine"].startswith("$"):
        target = call_target(ast, node, declared)
        bits, digits = word(node.get("constant"), node["type"])
        return dict(evidence="call_result", function=target, width=bits, hex=digits)
    if (node["kind"] == "Conversion" and node["operand"]["kind"] == "Call"
            and not node["operand"]["subroutine"].startswith("$")):
        source = node["operand"]
        target = call_target(ast, source, declared)
        raw, bits, signed = shape(node["type"], types)
        src, size, _ = shape(source["type"], types)
        require(bits == size, "call_cast_width")
        digits = word(source.get("constant"), src)[1]
        require(int(digits, 16) < 1 << (bits-int(signed))
                and word(node.get("constant"), raw) == (bits, digits), "call_cast_value")
        return dict(evidence="call_result_cast", function=target, width=bits, hex=digits)
    require("constant" in node, "requires_runtime")
    value = calculate(ast, node, declared, types, {})
    return dict(evidence="recomputed_binary", value=value, width=shape(node["type"], types)[1])


def runtime(ast, path, declared, types, orders, vectors):
    """Apply externally supplied binary vectors to a loop expression only."""
    from .rq_premises import references
    from .completeness_reference import digest

    node = at(ast, path)
    matches = [v for v in orders.values() if "loop" in v and path.startswith(v["loop"]+"/")]
    require(len(matches) == 1 and vectors and len(vectors) <= 8192, "loop_or_vectors")
    order, = matches
    bindings = {}
    iterator = None
    for _, ref in references(node, path):
        target, decl = declaration(ast, ref, declared)
        if decl["kind"] == "Parameter":
            continue
        name = decl["name"]
        require(bindings.setdefault(name, target) == target, "homonym")
        if list(identity(decl)) == order["iterator"]:
            iterator = name
    require(iterator is not None, "iterator_binding")
    results = []
    step = node["kind"] == "UnaryOp"
    if step:
        require(node["op"] in ("Postincrement", "Postdecrement") and node["type"] == "int"
                and node["operand"].get("symbol") == " ".join(order["iterator"])
                and path == order["loop"]+"/steps/0", "step")
    for vector in vectors:
        require(vector.keys() == bindings.keys() and vector[iterator] in order["potential_order"], "inputs")
        inputs = {bindings[name]: value for name, value in vector.items()}
        if step:
            old = calculate(ast, node["operand"], declared, types, inputs)
            new = old + (1 if node["op"] == "Postincrement" else -1)
            require(-(1 << 31) <= new < 1 << 31, "step_overflow")
            results.append([old, new])
        else:
            results.append(calculate(ast, node, declared, types, inputs))
    return dict(evidence="local_vectors", bindings=bindings, loop=order["loop"],
                inputs_sha256=digest(vectors), outputs_sha256=digest(results), count=len(results)), results
