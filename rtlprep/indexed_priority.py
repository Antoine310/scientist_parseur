"""Opt-in bounded packed destinations and total binary reads of unpacked memories."""
from .guarded_priority import Guarded, finite_index
from .native_ledger import require
from .native_spans import bounds


class Indexed(Guarded):
    def __init__(self, *args):
        super().__init__(*args)
        self.memory_reads = []

    def statement(self, node, path, tests, depth=0):
        if (node.kind.name != "ForLoop" or node.stopExpr is None or node.stopExpr.kind.name != "BinaryOp"
                or node.stopExpr.right.kind.name != "BinaryOp"):
            return super().statement(node, path, tests, depth)
        self.visit(depth)
        at = self.locate(node.syntax.getFirstToken().location)
        frame = self.frames.get(tuple(at)) if at else None
        # The independent header receipt checks the iterator identity, comparison and increment.
        require(frame and frame["domain"] and self.outer is None, "arithmetic loop header")
        var, = node.loopVars
        start, stop = finite_index(var.initializer), finite_index(node.stopExpr.right)
        require(frame["domain"] == dict(variable=var.name, start=start, stop_exclusive=stop, step=1)
                and start <= stop <= 256, "arithmetic loop domain")
        slot = frame["slot"]
        if start == stop:
            fact = dict(at=at, loop=slot, domain=frame["domain"], iterations=0)
            if fact not in self.specialized:
                self.specialized.append(fact)
            self.inactive(slot, "for", fact)
            return
        self.outer = self.binding
        try:
            for j in range(start, stop):
                self.binding = var, j
                self.statement(node.body, path+[(slot, "for")], tests, depth+1)
        finally:
            self.binding, self.outer = self.outer, None

    def expr(self, node, depth=0):
        if node.kind.name == "ElementSelect" and node.value.type.kind.name == "FixedSizeUnpackedArrayType":
            self.visit(depth)
            base, selector = node.value, node.selector
            require(base.kind.name == "NamedValue" and base.symbol.kind.name in ("Variable", "Net")
                    and node.type.isIntegral and not node.type.isSigned and 1 <= node.type.bitWidth <= 1024,
                    "memory shape")
            r, t = base.type.fixedRange, selector.type
            require(r.right == 0 and t.isIntegral and not t.isSigned and 1 <= t.bitWidth <= 8
                    and r.left+1 == 2**t.bitWidth, "incomplete memory domain")
            name, index = self.symbol(base), self.expr(selector, depth+1)
            self.reads.add(name)
            self.memory_reads.append(dict(at=self.locate(node.sourceRange.start), name=name, index=index,
                                          words=r.left+1, width=node.type.bitWidth))
            return f"{name}[{index}]"
        return super().expr(node, depth)

    def write(self, node, path, tests):
        if (node.kind.name != "Assignment" or node.left.kind.name != "ElementSelect"
                or node.left.value.kind.name != "ElementSelect"):
            return super().write(node, path, tests)
        require(not node.isCompound and not node.isNonBlocking and node.timingControl is None,
                "direct blocking matrix write")
        lhs = node.left
        base = lhs.value.value
        require(base.kind.name == "NamedValue" and base.symbol.kind.name == "Variable"
                and base.symbol not in self.iterators, "matrix base")
        span = bounds(node.syntax, self.locate)
        row = self.rows.get(tuple(span[0]))
        require(row and row["span"] == span and [(p["slot"], p["arm"]) for p in row["path"]] == path,
                "matrix path drift")
        dims, coords = [], []
        for part in (lhs.value, lhs):
            t = part.value.type
            require(t.kind.name == "PackedArrayType" and t.fixedRange.right == 0
                    and 0 <= t.fixedRange.left < 256, "matrix shape")
            dims.append(t.fixedRange.left+1)
            coords.append(finite_index(part.selector, [b for b in (self.outer, self.binding) if b]))
            require(coords[-1] < dims[-1], "matrix index out of bounds")
        name, width, cells = self.symbol(base), lhs.type.bitWidth, dims[0]*dims[1]
        require(cells <= 256 and lhs.type.isIntegral and not lhs.type.isSigned and 0 < width <= 1024
                and width == node.right.type.bitWidth and cells*width == base.type.bitWidth,
                "matrix width")
        group = self.targets.setdefault(name, dict(cells=cells, dimensions=dims, width=width,
                                                   indexed=True, events=[]))
        require(group.get("dimensions") == dims and group["width"] == width and len(group["events"]) < 4096,
                "mixed matrix writes")
        self.writes[str(row["slot"])] = dict(span=span, path=row["path"])
        group["events"].append(dict(slot=row["slot"], index=coords[0]*dims[1]+coords[1],
                                    tests=tests, coordinates=coords, value=self.expr(node.right),
                                    iteration=self.binding[1] if self.binding else None,
                                    outer_iteration=self.outer[1] if self.outer else None))

    def compile(self, node, files):
        result = super().compile(node, files)
        for group in self.targets.values():
            if "dimensions" in group:
                require(all("coordinates" in e for e in group["events"]), "mixed matrix writes")
        return dict(result, memory_reads=self.memory_reads)
