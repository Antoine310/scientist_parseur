"""Conservative extensions to H19. Keep the original compiler independently runnable."""
from .local_priority import _Block, lane, equation
from .native_ledger import require
from .native_spans import bounds


def _constant(node):
    from pyslang import SVInt
    if node.kind.name == "NamedValue" and node.symbol.kind.name == "Parameter":
        value = node.symbol.value.value
    elif node.kind.name == "IntegerLiteral":
        value = node.value
    else:
        raise ValueError("nonconstant label or bound")
    require(isinstance(value, SVInt) and not value.hasUnknown, "ambiguous constant")
    return int(value)


def _single(stmt):
    while stmt.kind.name in ("Block", "List"):
        if stmt.kind.name == "Block":
            require(stmt.blockKind.name == "Sequential", "parallel statements")
            stmt = stmt.body
        else:
            body = [x for x in stmt.list if x.kind.name != "Empty"]
            if len(body) != 1:
                return None
            stmt = body[0]
    return stmt


class Extended(_Block):
    """Expand two loop levels and substitute earlier whole assignments at read time."""

    def __init__(self, *args):
        super().__init__(*args)
        self.outer = None
        self.dependencies = []
        self.table = None
        self.remaining = 1_000_000

    def address(self, expr, depth):
        if self.outer and expr.selector.kind.name == "NamedValue" and expr.selector.symbol == self.outer[0]:
            saved, self.binding = self.binding, self.outer
            try:
                return super().address(expr, depth)
            finally:
                self.binding = saved
        return super().address(expr, depth)

    def statement(self, node, path, tests, depth=0):
        if node.kind.name == "ForLoop" and self.binding:
            require(self.outer is None, "more than two loop levels")
            self.outer, self.binding = self.binding, None
            try:
                super().statement(node, path, tests, depth)
            finally:
                self.binding, self.outer = self.outer, None
        else:
            super().statement(node, path, tests, depth)

    def write(self, node, path, tests):
        super().write(node, path, tests)
        if self.outer:
            lhs = node.left
            target = lhs.value if lhs.kind.name == "ElementSelect" else lhs
            event = self.targets[target.symbol.name]["events"][-1]
            event["outer_iteration"] = self.outer[1]

    def expr(self, node, depth=0):
        kind = node.kind.name
        if not self.table and kind == "NamedValue" and node.symbol.name in self.targets:
            name = self.symbol(node)
            row = self.targets[name]
            require(not row["indexed"] and not node.type.isSigned and node.type.bitWidth == row["width"] == 1,
                    "partial temporary")
            terms = lane(row["events"], 0)
            text = equation(terms)
            self.remaining -= len(text)
            require(self.remaining >= 0, "substitution budget")
            self.dependencies.append(dict(target=name, after=len(row["events"]),
                                          at=self.locate(node.sourceRange.start)))
            return "("+text+")"
        if self.table and kind == "RangeSelect":
            require(node.selectionKind.name == "Simple" and node.value.kind.name == "NamedValue",
                    "slice form")
            hi, lo = _constant(node.left), _constant(node.right)
            t = node.value.type
            require(t.kind.name == "PackedArrayType" and t.fixedRange.right == 0
                    and t.fixedRange.left == t.bitWidth-1 and 0 <= lo <= hi < t.bitWidth
                    and node.type.bitWidth == hi-lo+1, "slice bounds")
            return f"{self.expr(node.value, depth+1)}[{hi}:{lo}]"
        if self.table and kind == "Concatenation":
            require(1 <= len(node.operands) <= 64 and
                    sum(x.type.bitWidth for x in node.operands) == node.type.bitWidth, "concatenation")
            return "{"+", ".join(self.expr(x, depth+1) for x in node.operands)+"}"
        return super().expr(node, depth)

    def flat(self, node):
        selector = node.expr
        width = selector.type.bitWidth
        require(node.condition.name == "Normal" and selector.kind.name == "NamedValue"
                and 0 < width <= 8 and not selector.type.isSigned, "case selector")
        key = self.expr(selector)
        frame = self.frames[tuple(self.locate(node.syntax.getFirstToken().location))]
        cases, owner = [], {}
        for j, item in enumerate(node.items):
            codes = []
            for label in item.expressions:
                if label.kind.name == "Conversion":
                    require(label.isImplicit and label.operand.type.bitWidth == width, "label conversion")
                    label = label.operand
                code = _constant(label)
                require(not label.type.isSigned and label.type.bitWidth == width and
                        0 <= code < 2**width and code not in owner, "case label overlap or width")
                codes.append(code)
                owner[code] = j
            require(codes, "empty item")
            cases.append((f"item{j}", codes, item.stmt))
        missing = sorted(set(range(2**width))-owner.keys())
        if node.defaultCase is not None:
            cases.append(("default", missing, node.defaultCase))
        else:
            require(not missing, "incomplete selector domain")
        require(cases and len(cases) <= 257, "case budget")
        self.table = dict(selector=key, width=width, qualifier=node.check.name, arms=[])
        # The last item is only an algebraic fallback once totality and disjointness hold.
        for arm, codes, stmt in reversed(cases):
            action = _single(stmt)
            require(action and action.kind.name == "ExpressionStatement"
                    and action.expr.kind.name == "Assignment"
                    and action.expr.left.kind.name == "NamedValue", "non-flat arm")
            test = " || ".join(f"({key} == {width}'d{v})" for v in codes)
            self.write(action.expr, [(frame["slot"], arm)], [] if not self.targets else [f"({test})"])
            require(len(self.targets) == 1, "mixed case targets")
            event = next(iter(self.targets.values()))["events"][-1]
            self.table["arms"].append(dict(arm=arm, codes=codes, slot=event["slot"]))

    def compile(self, node, files):
        top = _single(node.body)
        if top is not None and top.kind.name == "Case":
            require(node.procedureKind.name == "AlwaysComb", "combinational block required")
            self.flat(top)
            require(not self.reads.intersection(self.targets) and len(self.writes) == len(self.rows),
                    "case feedback or missing site")
            span = bounds(node.syntax, self.locate)
            result = dict(instance=self.owner, process=self.slot, span=span, file=files[span[0][0]],
                          writes=self.writes, targets=self.targets, partition=self.table)
        else:
            result = super().compile(node, files)
            if self.dependencies:
                result["reads_after_writes"] = self.dependencies
        return result


class FixedRead(Extended):
    """Experimental read-only literal bit selection on a named descending vector."""

    def expr(self, node, depth=0):
        if (node.kind.name == "ElementSelect" and node.selector.kind.name == "IntegerLiteral"
                and node.value.kind.name == "NamedValue" and node.value.symbol.kind.name in ("Net", "Variable")):
            self.visit(depth)
            vector = node.value.type
            index = _constant(node.selector)
            require(vector.kind.name == "PackedArrayType" and vector.fixedRange.right == 0
                    and vector.fixedRange.left == vector.bitWidth-1 and 1 <= vector.bitWidth <= 256
                    and node.type.bitWidth == 1 and not node.type.isSigned
                    and node.value.symbol.name not in self.targets
                    and 0 <= index < vector.bitWidth, "fixed read bounds")
            return f"{self.expr(node.value, depth+1)}[{index}]"
        return super().expr(node, depth)
