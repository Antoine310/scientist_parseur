"""Local structural witnesses between selected combinational and edge-sensitive processes."""
from .control_text import nominal
from .native_census import census
from .native_ledger import require


def base(expr):
    while expr.kind.name in ("RangeSelect", "ElementSelect"):
        expr = expr.value
    if expr.kind.name != "NamedValue" or expr.hasHierarchicalReference:
        return None
    return expr.symbol


def data_shapes(comb, ff):
    """Require a single local binding per data signal, including event sources."""
    symbols, shapes, indices = {}, {}, set()

    def visit(node):
        if node.kind.name == "ForLoop":
            indices.update(node.loopVars)
        if node.kind.name != "NamedValue" or node.symbol in indices or node.symbol.kind.name == "Parameter":
            return
        name, t = node.symbol.name, node.type.canonicalType
        require(not node.hasHierarchicalReference and symbols.setdefault(name, node.symbol) == node.symbol,
                "ambiguous data symbol")
        axes = []
        while t.kind.name in ("PackedArrayType", "FixedSizeUnpackedArrayType"):
            require(not t.isSigned, "signed array")
            axes.append(["packed" if t.isIntegral else "unpacked", t.fixedRange.left, t.fixedRange.right])
            t = t.elementType.canonicalType
        require(t.kind.name == "ScalarType" and t.isFourState and not t.isSigned, "non-logic element")
        shapes[name] = axes

    comb.body.visit(visit)
    ff.body.visit(visit)
    return shapes


def transfers(comb, ff, locate, context):
    """Match the actual bound d and q symbols. No claims about enabled edges or global drivers."""
    require(comb.procedureKind.name == "AlwaysComb" and ff.procedureKind.name == "AlwaysFF"
            and ff.body.kind.name == "Timed" and ff.body.timing.kind.name == "EventList", "process pair")
    edges = []
    for event in ff.body.timing.events:
        require(event.kind.name == "SignalEvent" and event.iffCondition is None
                and event.expr.kind.name == "NamedValue" and base(event.expr) is not None
                and event.expr.type.bitWidth == 1 and event.edge.name in ("PosEdge", "NegEdge"),
                "unqualified event")
        edges.append([event.edge.name, event.expr.symbol.name])
    comb_writes, updates = [], []

    def store(expr):
        if expr.kind.name == "Assignment":
            require(base(expr.left) is not None and not expr.isNonBlocking, "comb destination")
            comb_writes.append(expr)

    comb.body.visit(store)

    def visit(stmt, path, level):
        require(level < 64, "edge path budget")
        kind = stmt.kind.name
        if kind == "Block":
            require(stmt.blockKind.name == "Sequential", "parallel region")
            visit(stmt.body, path, level+1)
        elif kind == "List":
            for child in stmt.list:
                visit(child, path, level+1)
        elif kind == "VariableDeclaration":
            require(stmt.symbol in iterators, "local state")
        elif kind == "Conditional":
            require(len(stmt.conditions) == 1 and stmt.conditions[0].pattern is None
                    and stmt.check.name == "None_", "edge predicate")
            text = str(stmt.conditions[0].expr.syntax).strip()
            for arm, body in ((True, stmt.ifTrue), (False, stmt.ifFalse)):
                if body is not None:
                    visit(body, path+[[text, arm]], level+1)
        elif kind == "ForLoop":
            domain = nominal(stmt, context)
            require(domain and domain["step"] == 1 and domain["start"] < domain["stop_exclusive"] <= 256,
                    "edge loop")
            visit(stmt.body, path+[domain], level+1)
        else:
            require(kind == "ExpressionStatement" and stmt.expr.kind.name == "Assignment",
                    "unsupported edge statement")
            expr = stmt.expr
            require(expr.isNonBlocking and not expr.isCompound and expr.timingControl is None
                    and base(expr.left) is not None and base(expr.left) not in iterators, "edge write")
            updates.append((expr, path))

    def collect(stmt):
        if stmt.kind.name == "ForLoop":
            iterators.update(stmt.loopVars)

    iterators = set()
    ff.body.stmt.visit(collect)
    visit(ff.body.stmt, [], 0)
    links, receipts = [], []
    for expr, path in updates:
        pos = locate(expr.sourceRange.start)
        # Expression syntax can be absent on implicit conversions. Preserve the source assignment.
        text = str(expr.syntax).strip().splitlines()
        require(pos and all(s.strip().startswith("//") for s in text[:-1]), "nonphysical edge write")
        receipts.append(dict(at=pos, path=path, assignment=text[-1].strip()))
        q, d = base(expr.left), base(expr.right)
        if d is None or q == d:
            continue
        drivers = [w for w in comb_writes if base(w.left) == d]
        consumers = [w for w in comb_writes if (read := base(w.right)) is not None and read == q]
        if drivers and consumers:
            require(sum(base(w.left) == q for w, _ in updates) == 1, "multiple register sites")
            links.append(dict(at=pos, d=d.name, q=q.name, width=expr.left.type.bitWidth,
                              producers=[locate(w.sourceRange.start) for w in drivers],
                              consumers=[locate(w.sourceRange.start) for w in consumers]))
    require(links, "unbound feedback pair")
    return dict(edges=edges, updates=receipts, links=links, shapes=data_shapes(comb, ff))


def register_links(design, root, ref, pairs):
    """pairs maps (instance, combinational slot) to an edge process slot."""
    from pyslang import ast, SVInt

    wanted = {o for o, _ in pairs}
    processes, metadata, found = {}, {}, {}
    require(len(wanted) == len(pairs) > 0, "one pair per owner")

    by_owner = {o: (s, edge) for (o, s), edge in pairs.items()}

    def observe(o, s, family, node, locate):
        if o not in wanted:
            return
        if family == "instance":
            params = {}
            for p in node.body.parameters:
                if p.kind.name == "Parameter":
                    v = p.value.value
                    require(isinstance(v, SVInt) and not v.hasUnknown, "ambiguous parameter")
                    params[p.name] = int(v)
            metadata[o] = params, ast.EvalContext(node)
        if family == "process" and s in by_owner[o]:
            processes[o, s] = node
            comb, edge = by_owner[o]
            if (o, comb) in processes and (o, edge) in processes:
                params, ctx = metadata[o]
                require((o, comb) not in found, "duplicate process")
                writer = processes[o, edge]
                found[o, comb] = dict(parameters=params, process=edge, at=locate(writer.location),
                                      **transfers(processes[o, comb], writer, locate, ctx))

    actual = census(design, root, observe_location=observe)
    require(actual == ref and pairs.keys() == found.keys(), "changed census or missing link")
    return found
