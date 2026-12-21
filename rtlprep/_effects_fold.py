"""Conservative reductions on elaborated assignment contexts, before aliasing."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import pyslang
from pyslang import ast, syntax as syn

from ._effects_sv import MAX_VISITS, Word, bounds, join, require, tokens, truth


@dataclass(frozen=True)
class Write:
    """One elaboration of a source site. Several iterations can share a site."""
    target: ast.Type
    rhs: ast.Expression
    syntax: syn.SyntaxNode
    mode: str

    def audit(self) -> dict:
        stages = []
        expr = self.rhs
        while True:
            stages.append(dict(kind=expr.kind.name, type=str(expr.type), bits=expr.type.bitWidth,
                               signed=expr.type.isSigned, four_state=expr.type.isFourState))
            if not isinstance(expr, ast.ConversionExpression):
                break
            expr = expr.operand
        return dict(byte=bounds(self.syntax)[0], mode=self.mode,
                    target=str(self.target), bits=self.target.bitWidth, conversions=stages)


def integer(expr) -> int | None:
    if truth(expr) is None:
        return None
    return int(expr.constant.value)


def flat(t) -> bool:
    t = t.canonicalType
    return not t.isSigned and (t.isScalar or (
        isinstance(t, ast.PackedArrayType) and t.elementType.isScalar))


def unsigned_input(expr) -> bool:
    return (isinstance(expr, ast.NamedValueExpression) and flat(expr.type)
            and expr.syntax is not None and expr.syntax.kind.name == "IdentifierName")


def selection(expr, offset: int, width: int) -> str | None:
    if not unsigned_input(expr) or offset < 0 or offset + width > expr.type.bitWidth:
        return None
    name = join(tokens(expr.syntax))
    if width == expr.type.bitWidth:
        return name
    r = expr.type.canonicalType.fixedRange
    step = 1 if r.left >= r.right else -1
    lo = r.right + step * offset
    hi = lo + step * (width - 1)
    return name + (f"[{lo}]" if width == 1 else f"[{hi}:{lo}]")


def simplify(w: Write) -> tuple[str, str] | None:
    """Only whole unsigned RHSs. No motion across assignments or explicit casts."""
    if not flat(w.target):
        return None
    e, width = w.rhs, w.target.bitWidth
    if w.mode == "initializer" and join(tokens(w.syntax)) == "0" and integer(e) == 0:
        return "'0", "context-sized zero initializer"
    if isinstance(e, ast.ConversionExpression):
        if not e.isImplicit or not flat(e.operand.type) or e.operand.type.bitWidth < width:
            return None
        e = e.operand
    if isinstance(e, ast.ConditionalExpression) and len(e.conditions) == 1:
        cond = e.conditions[0]
        if cond.pattern is not None:
            return None
        choice = truth(cond.expr)
        # 0 && x / 1 || x remain decisive even when x is X or Z.
        if (choice is None and isinstance(cond.expr, ast.BinaryExpression)
                and isinstance(cond.expr.left, ast.NamedValueExpression)):
            absorbing = {"LogicalAnd": False, "LogicalOr": True}.get(cond.expr.op.name)
            rhs = cond.expr.right
            known = truth(rhs)
            if (isinstance(rhs, ast.NamedValueExpression) and isinstance(rhs.symbol, ast.ParameterSymbol)
                    and isinstance(rhs.symbol.value.value, pyslang.SVInt)
                    and not rhs.symbol.value.value.hasUnknown):
                known = bool(int(rhs.symbol.value.value))
            if absorbing is not None and known is absorbing:
                choice = absorbing
        if choice is not None:
            e = e.left if choice else e.right
            if isinstance(e, ast.ReplicationExpression) and flat(e.type) and e.type.bitWidth == width:
                if e.syntax and e.syntax.kind.name == "MultipleConcatenationExpression" and integer(e) is None:
                    count = integer(e.count)
                    if count is not None and 0 < count < 2**31 and e.concat.syntax:
                        return "{" + str(count) + join(tokens(e.concat.syntax)) + "}", "constant mux replication"
                    return join(tokens(e.syntax)), "constant mux replication"
            if unsigned_input(e) and e.type.bitWidth == width:
                return join(tokens(e.syntax)), "constant mux"
        elif width < e.type.bitWidth and cond.expr.syntax is not None:
            # Bitwise X/Z merge commutes with truncating equal-width vectors.
            if all(unsigned_input(arm) and arm.type.bitWidth == e.type.bitWidth
                   for arm in (e.left, e.right)):
                a, b = [selection(x, 0, width) for x in (e.left, e.right)]
                return f"({join(tokens(cond.expr.syntax))})?{a}:{b}", "low mux lanes"
    if isinstance(e, ast.BinaryExpression) and e.op.name == "LogicalShiftRight":
        amount = integer(e.right)
        if amount is not None and unsigned_input(e.left) and e.type.bitWidth == e.left.type.bitWidth:
            span = selection(e.left, amount, width)
            if span:
                return span, "logical shift and truncation"
    if unsigned_input(e) and e.type.bitWidth > width:
        return selection(e, 0, width), "low bits"
    if isinstance(e, ast.RangeSelectExpression) and e.selectionKind.name == "Simple" and unsigned_input(e.value):
        hi, lo = integer(e.left), integer(e.right)
        r = e.value.type.canonicalType.fixedRange
        if hi is not None and lo is not None and width <= e.type.bitWidth and (
                min(r.left, r.right) <= min(hi, lo) <= max(hi, lo) <= max(r.left, r.right)):
            span = selection(e.value, abs(r.right - lo), width)
            if span:
                return span, "compose slices"
    if e.type.bitWidth == width and flat(e.type) and width <= 256:
        val = integer(e)
        if val == 0 or val == (1 << width) - 1:
            if w.mode != "initializer" and (val == 0 or width == 1):
                return str(val), "uniform constant"
            return ("'0" if val == 0 else "'1"), "uniform constant"
    return None


def collect(inst, buf):
    writes, dimensions, indices = [], [], []
    count = 0

    def visit(n):
        nonlocal count
        count += 1
        require(count <= MAX_VISITS, "expression budget")
        if isinstance(n, ast.InstanceSymbol) or (
                isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol))
                and n.isUninstantiated):
            return ast.VisitAction.Skip
        if (isinstance(n, ast.ConcatenationExpression) and n.syntax is not None
                and n.syntax.sourceRange.start.buffer == buf and n.syntax.kind.name == "ConcatenationExpression"
                and isinstance(n.syntax.parent, (syn.BinaryExpressionSyntax, syn.ConditionalExpressionSyntax))
                and not (isinstance(n.syntax.parent, syn.BinaryExpressionSyntax)
                         and bounds(n.syntax.parent.left) == bounds(n.syntax))):
            constant = integer(n)
            value = None
            if (flat(n.type) and not n.type.isFourState and 1 <= n.type.bitWidth <= 64
                    and constant is not None and 0 <= constant < (1 << n.type.bitWidth)):
                literal = f"{n.type.bitWidth}'d{constant}"
                if len(literal) < len(join(tokens(n.syntax))):
                    value = literal, "sized constant concatenation"
            indices.append((bounds(n.syntax), value))
        if isinstance(n, (ast.RangeSelectExpression, ast.ReplicationExpression)):
            operands = [n.count] if isinstance(n, ast.ReplicationExpression) else [n.left, n.right]
            for e in operands:
                if e.syntax and e.syntax.sourceRange.start.buffer == buf and e.type.isIntegral:
                    value = integer(e)
                    replacement = None
                    if value is not None and 0 <= value < 2**31 and e.type.bitWidth == 32 and e.type.isSigned:
                        replacement = str(value), "constant index"
                    indices.append((bounds(e.syntax), replacement))
        if isinstance(n, ast.AssignmentExpression):
            s = n.syntax
            if (isinstance(s, syn.BinaryExpressionSyntax) and s.sourceRange.start.buffer == buf
                    and not n.isCompound and not n.timingControl and not n.isLValueArg
                    and isinstance(s.parent, (syn.ExpressionStatementSyntax, syn.ContinuousAssignSyntax))
                    and s.operatorToken.rawText in ("=", "<=")):
                mode = "drive" if isinstance(s.parent, syn.ContinuousAssignSyntax) else (
                    "scheduled" if n.isNonBlocking else "immediate")
                writes.append(Write(n.left.type, n.right, s.right, mode))
        if isinstance(n, (ast.VariableSymbol, ast.NetSymbol)) and isinstance(n.syntax, syn.DeclaratorSyntax):
            if (n.syntax.sourceRange.start.buffer == buf and n.syntax.parent.kind.name == "PortDeclaration"
                    and isinstance(n.type.canonicalType, ast.PackedArrayType)
                    and n.type.canonicalType.elementType.isScalar):
                ranges = []
                n.syntax.parent.visit(lambda x: ranges.append(x) if isinstance(x, syn.VariableDimensionSyntax) else None)
                if len(ranges) == 1:
                    r = n.type.canonicalType.fixedRange
                    dimensions.append((ranges[0], f"[{r.left}:{r.right}]"))
            s = n.syntax
            if s.sourceRange.start.buffer != buf or not isinstance(
                    s.parent, (syn.DataDeclarationSyntax, syn.NetDeclarationSyntax)):
                return
            if s.initializer and n.initializer:
                writes.append(Write(n.type, n.initializer, s.initializer.expr, "initializer"))
            dims = getattr(s.parent.type, "dimensions", ())
            t = n.type.canonicalType
            if (len(dims) == 1 and len(s.dimensions) == 1 and isinstance(t, ast.FixedSizeUnpackedArrayType)
                    and isinstance(t.elementType.canonicalType, ast.PackedArrayType)
                    and t.elementType.canonicalType.elementType.isScalar):
                outer, inner = t.fixedRange, t.elementType.canonicalType.fixedRange
                dimensions.append((s.dimensions[0], f"[{outer.left}:{outer.right}]"))
                dimensions.append((dims[0], f"[{inner.left}:{inner.right}]"))
            if len(dims) == 1 and isinstance(n.type.canonicalType, ast.PackedArrayType):
                r = n.type.canonicalType.fixedRange
                dimensions.append((dims[0], f"[{r.left}:{r.right}]"))

    inst.body.visit(visit)
    return writes, dimensions, indices


def apply(inst, buf, cut: list[Word], manager, log, enabled: bool):
    writes, dims, indices = collect(inst, buf)
    audit = [w.audit() for w in writes]
    if not enabled:
        return cut, audit
    candidates = defaultdict(set)
    for w in writes:
        candidates[bounds(w.syntax)].add(simplify(w))
    for node, dim in dims:
        candidates[bounds(node)].add((dim, "elaborated range"))
    for span, result in indices:
        candidates[span].add(result)
    edits = {}
    for (lo, hi), results in candidates.items():
        if len(results) == 1 and None not in results:
            if lo not in edits or edits[lo][0] < hi:
                edits[lo] = (hi, *next(iter(results)))

    out, i = [], 0
    while i < len(cut):
        pos = cut[i].pos
        if pos not in edits:
            out.append(cut[i])
            i += 1
            continue
        end, new, why = edits[pos]
        j = i + 1
        while j < len(cut) and 0 <= cut[j].pos < end:
            j += 1
        old = join(cut[i:j])
        if old != new:
            line = manager.getLineNumber(pyslang.SourceLocation(buf, pos))
            log.append(dict(line=line, start_byte=pos, end_byte=end, reason=why, before=old, after=new))
            # Retain the origin on each new token for the subsequent control tree.
            if why == "elaborated range":
                tree = syn.SyntaxTree.fromText("module t; wire " + new + " x; endmodule")
                replacement = tokens(tree.root)[4:-3]
            else:
                tree = syn.SyntaxTree.fromText("module t; assign x=" + new + "; endmodule")
                replacement = tokens(tree.root)[6:-2]
            require(not any(d.isError() for d in tree.diagnostics), "invalid folded expression")
            out.extend(Word(w.text, w.kind, pos) for w in replacement)
        else:
            out.extend(cut[i:j])
        i = j
    return out, audit


def lanes(words: list[Word], inst) -> tuple[str, str] | None:
    """Recognize a whole bank of parallel bit copies, including repeated interleaves."""
    import re
    ports = {p.name: p for p in inst.body.portList if isinstance(p, ast.PortSymbol)}
    if not ports or any(not flat(p.type) or p.type.bitWidth > 65536 or
                        p.type.canonicalType.fixedRange.right != 0 or
                        p.type.canonicalType.fixedRange.left < 0 for p in ports.values()):
        return None
    pattern = r"([a-zA-Z_]\w*)\[(\d{1,6})(?::(\d{1,6}))?\]"
    groups, used = defaultdict(list), defaultdict(set)
    statements = join(words).split(";")
    if statements.pop():
        return None
    for stmt in statements:
        match = re.fullmatch("assign " + pattern + "=" + pattern, stmt)
        if not match:
            return None
        dst, dh, dl, src, sh, sl = match.groups()
        if (dst not in ports or src not in ports or ports[dst].direction.name != "Out"
                or ports[src].direction.name != "In"):
            return None
        dl, sl = int(dl or dh), int(sl or sh)
        width = int(dh) - dl + 1
        if not (width == int(sh) - sl + 1 > 0 and int(dh) < ports[dst].type.bitWidth
                and int(sh) < ports[src].type.bitWidth):
            return None
        groups[dst, src, width].append((dl, sl))
        used[src].update(range(sl, int(sh) + 1))
    if not groups or len(statements) < 3 * len(groups):
        return None
    count = len(next(iter(groups.values())))
    index = "i"
    while index in ports or any(p.name == index for p in inst.body.parameters):
        index += "_"

    def span(base, step, width):
        at = index if step == 1 else f"{step}*{index}"
        if base:
            at += f"+{base}"
        return f"[{at}]" if width == 1 else f"[{at}+:{width}]"

    lines = []
    for (dst, src, width), sites in groups.items():
        if len(sites) != count or count < 3:
            return None
        d, s = sites[0]
        dx, sx = sites[1][0] - d, sites[1][1] - s
        if min(dx, sx) < width or any(pair != (d + j*dx, s + j*sx)
                                     for j, pair in enumerate(sites)):
            return None
        lines.append(f"assign {dst}{span(d, dx, width)}={src}{span(s, sx, width)};")
    gaps = []
    for src, bits in used.items():
        last = ports[src].type.bitWidth - 1
        if len(bits) == max(bits) + 1 and max(bits) < last:
            first = max(bits) + 1
            gaps.append(f"{src}[{last}:{first}]" if first < last else f"{src}[{last}]")
    body = f"for(genvar {index}=0;{index}<{count};{index}++) begin " + " ".join(lines) + " end"
    return body, ("unused " + ", ".join(gaps) if gaps else "")
