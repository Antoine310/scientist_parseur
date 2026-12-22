"""Opt-in local binary choices. H20 remains the independent compiler of record."""
from .extended_priority import Extended, _constant, _single
from .local_priority import lane
from .native_ledger import require
from .native_spans import bounds


def finite_index(node, bindings=(), depth=0):
    """Unsigned +/- without wrap. Signed nonnegative literal and genvar leaves are allowed."""
    require(depth <= 12 and node.type.isIntegral and 1 <= node.type.bitWidth <= 64,
            "index shape")
    kind = node.kind.name
    if kind == "NamedValue" and node.symbol.kind.name != "Parameter":
        candidates = [i for symbol, i in bindings if symbol == node.symbol]
        require(len(candidates) == 1, "index is not a bound iterator")
        value = candidates[0]
    elif kind == "BinaryOp":
        require(not node.type.isSigned and node.op.name in ("Add", "Subtract")
                and node.left.type.bitWidth == node.right.type.bitWidth == node.type.bitWidth,
                "index arithmetic")
        left = finite_index(node.left, bindings, depth+1)
        right = finite_index(node.right, bindings, depth+1)
        value = left + right if node.op.name == "Add" else left - right
    elif kind == "Conversion":
        require(node.isImplicit and node.type.bitWidth == node.operand.type.bitWidth, "index conversion")
        value = finite_index(node.operand, bindings, depth+1)
    else:
        value = _constant(node)
    require(0 <= value < 1 << (node.type.bitWidth - int(node.type.isSigned)), "index overflow")
    return value


def fixed_guard(expr):
    """Only an elaborated scalar parameter or its immediate packed member is eligible."""
    from pyslang import SVInt

    field = expr.kind.name == "MemberAccess"
    base = expr.value if field else expr
    if (base.kind.name != "NamedValue" or base.symbol.kind.name != "Parameter"
            or base.hasHierarchicalReference or not expr.type.isIntegral or expr.type.bitWidth != 1):
        return None
    value = base.symbol.value.value
    require(isinstance(value, SVInt), "nonintegral guard")
    if field:
        require(base.type.canonicalType.kind.name == "PackedStructType", "nonpacked guard")
        offset = expr.member.bitOffset
        require(0 <= offset < value.bitWidth, "parameter field offset")
        value = value.slice(offset, offset)
    require(not value.hasUnknown, "unknown guard")
    return bool(int(value))


class Guarded(Extended):
    """Accept bounded indices and keep disabled writes in the lexical inventory."""

    def __init__(self, *args):
        super().__init__(*args)
        self.disabled = {}
        self.specialized = []
        self.choices = []

    def address(self, expr, depth):
        selector = expr.selector
        if selector.kind.name == "NamedValue" and selector.symbol.kind.name != "Parameter":
            return super().address(expr, depth)
        t = expr.value.type
        require(t.kind.name == "PackedArrayType" and t.fixedRange.right == 0
                and 0 <= t.fixedRange.left < 256, "fixed packed domain")
        index = finite_index(selector, [b for b in (self.binding, self.outer) if b])
        require(index <= t.fixedRange.left, "fixed index out of bounds")
        return t.fixedRange.left+1, index

    def expr(self, node, depth=0):
        if node.kind.name == "NamedValue" and node.symbol.name in self.targets:
            require(self.targets[node.symbol.name]["events"], "read of a local destination")
        if node.kind.name == "ConditionalOp":
            self.visit(depth)
            require(len(node.conditions) == 1 and node.conditions[0].pattern is None,
                    "compound predicate")
            pred = node.conditions[0].expr
            width = node.type.bitWidth
            require(pred.type.isIntegral and pred.type.bitWidth == 1 and 0 < width <= 1024
                    and all(x.type.isIntegral and not x.type.isSigned and x.type.bitWidth == width
                            for x in (node, node.left, node.right)), "conditional shape")
            cond, yes, no = [self.expr(x, depth+1) for x in (pred, node.left, node.right)]
            require(sum(map(len, (cond, yes, no))) <= 65520, "conditional budget")
            self.choices.append(dict(at=self.locate(node.syntax.question.location), condition=cond,
                                     iterations=[b[1] for b in (self.outer, self.binding) if b],
                                     yes=yes, no=no, width=width))
            return f"({cond} ? {yes} : {no})"
        if node.kind.name == "NamedValue" and node.symbol.kind.name == "EnumValue":
            self.visit(depth)
            require(node.type.isIntegral and not node.type.isSigned, "signed enumeration")
            return self.literal(node.symbol.value.value, node.type.bitWidth)
        return super().expr(node, depth)

    def inactive(self, slot, arm, reason):
        for row in self.rows.values():
            if any(step["slot"] == slot and step["arm"] == arm for step in row["path"]):
                key = str(row["slot"])
                require(key not in self.writes or key in self.disabled, "active write marked inactive")
                self.disabled[key] = reason
                self.writes[key] = dict(span=row["span"], path=row["path"], inactive=reason)

    def statement(self, node, path, tests, depth=0):
        if (node.kind.name == "Conditional" and node.check.name == "None_"
                and len(node.conditions) == 1 and node.conditions[0].pattern is None):
            pred = node.conditions[0].expr
            value = fixed_guard(pred)
            if value is not None:
                self.visit(depth)
                at = self.locate(node.syntax.getFirstToken().location)
                require(at and tuple(at) in self.frames, "missing constant guard")
                slot = self.frames[tuple(at)]["slot"]
                fact = dict(at=at, guard=slot, value=value, source=str(pred.syntax).strip())
                self.specialized.append(fact)
                self.inactive(slot, "else" if value else "then", fact)
                branch = node.ifTrue if value else node.ifFalse
                if branch is not None:
                    self.statement(branch, path+[(slot, "then" if value else "else")], tests, depth+1)
                return
        super().statement(node, path, tests, depth)

    def ladder(self, top):
        """All leaves must be a single whole blocking assignment to the same target."""
        target, leaves = None, 0
        while top is not None and top.kind.name == "Conditional":
            require(top.ifFalse is not None, "incomplete ladder")
            leaf = _single(top.ifTrue)
            require(leaf is not None and leaf.kind.name == "ExpressionStatement"
                    and leaf.expr.kind.name == "Assignment" and leaf.expr.left.kind.name == "NamedValue",
                    "ladder leaf")
            symbol = leaf.expr.left.symbol
            require(target is None or symbol == target, "ladder targets")
            target, leaves = symbol, leaves+1
            top = _single(top.ifFalse)
        require(top is not None and top.kind.name == "ExpressionStatement" and
                top.expr.kind.name == "Assignment" and top.expr.left.kind.name == "NamedValue"
                and top.expr.left.symbol == target, "ladder fallback")
        return leaves+1

    def compile(self, node, files):
        top = _single(node.body)
        if top is not None and top.kind.name == "Conditional":
            require(node.procedureKind.name == "AlwaysComb", "combinational block required")
            size = self.ladder(top)
            self.statement(node.body, [], [])
            require(len(self.targets) == 1 and not self.disabled and not self.dependencies
                    and not self.reads.intersection(self.targets)
                    and len(self.writes) == len(self.rows) == size, "non-total ladder")
            events = next(iter(self.targets.values()))["events"]
            # The first event is last in lane priority. Drop its test only for the
            # algebraic fallback of a structurally exhaustive disjoint ladder.
            require(len(events) == size, "ladder cardinality")
            fallback = events[0]["tests"]
            events[0]["tests"] = []
            lane(events, 0)
            span = bounds(node.syntax, self.locate)
            result = dict(instance=self.owner, process=self.slot, span=span, file=files[span[0][0]],
                          writes=self.writes, targets=self.targets, fallback_tests=fallback)
        else:
            result = super().compile(node, files)
        require(self.targets and not any(str(e["slot"]) in self.disabled for t in self.targets.values()
                                         for e in t["events"]), "inactive or empty target")
        return dict(result, choices=self.choices, specialized=self.specialized)
