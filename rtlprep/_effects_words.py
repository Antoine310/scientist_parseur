"""Structural reductions on a reparsed, instance-specialised token stream."""
from __future__ import annotations

from collections import Counter, defaultdict
import re

from pyslang import syntax as syn

from ._effects_sv import IDENT, bounds, join, reparse, tokens


def rewrite(words, replacements):
    result, until = [], -1
    for w in words:
        if w.pos < until:
            continue
        if w.pos in replacements:
            until, fragment = replacements[w.pos]
            result.extend(fragment)
        else:
            result.append(w)
    return reparse(join(result))


def implicit_event(statement):
    """Removing the last read in an implicit process may remove a trigger."""
    p = statement.parent
    while p is not None:
        if (isinstance(p, syn.TimingControlStatementSyntax)
                and p.timingControl.kind.name == "ImplicitEventControl"):
            return True
        if isinstance(p, syn.ProceduralBlockSyntax):
            return p.kind.name in ("AlwaysCombBlock", "AlwaysLatchBlock")
        p = p.parent
    return True


def closed_values(root, words, private, log):
    """Prune entire private cells with only pure, unread, whole-cell writes."""
    sites = Counter(w.text for w in words if w.kind == "Identifier")
    definitions, writes, reads = {}, defaultdict(list), defaultdict(list)
    safe = set(private)

    def visit(n):
        if isinstance(n, syn.DataDeclarationSyntax):
            text = join(tokens(n))
            match = re.fullmatch(r"(?:logic|reg)(?:\[\d+:\d+\])?\s*(\w+)(?:='[01])?;", text)
            if match and match[1] in safe:
                definitions[match[1]] = n
        if isinstance(n, syn.ContinuousAssignSyntax):
            # A private probe of a simple packed slice cannot affect its source.
            m = re.fullmatch(r"assign (\w+)=(\w+)\[\d+:\d+\];", join(tokens(n)))
            if m and m[1] in safe and m[1] != m[2]:
                writes[m[1]].append(n)
                reads[m[1]].append(m[2])
        if not (isinstance(n, syn.ExpressionStatementSyntax)
                and isinstance(n.parent, syn.BlockStatementSyntax)
                and isinstance(n.expr, syn.BinaryExpressionSyntax)
                and n.expr.operatorToken.rawText in ("=", "<=") and not len(n.attributes) and not n.label):
            return
        lhs = join(tokens(n.expr.left))
        if lhs not in safe:
            return
        rhs = tokens(n.expr.right)
        # Exclude calls, casts, assignments, increments, timing, arbitrary operators.
        if any(w.kind not in ("Identifier", "IntegerLiteral")
               and w.text not in ("[", "]", ":", "?", "(", ")", ">>", "'0", "'1") for w in rhs):
            return
        if any(a.kind == "Identifier" and b.text == "(" for a, b in zip(rhs, rhs[1:])):
            return
        if any(w.kind == "Identifier" for w in rhs) and implicit_event(n):
            return
        writes[lhs].append(n)
        reads[lhs].extend(w.text for w in rhs if w.kind == "Identifier")

    root.visit(visit)
    edits = {}
    while True:
        unused = [k for k in definitions if sites[k] == len(writes[k]) + 1]
        if not unused:
            break
        for key in unused:
            nodes = [definitions.pop(key), *writes[key]]
            log.append(dict(reason="private cell without reads", name=key, writes=len(nodes)-1))
            for node in nodes:
                lo, hi = bounds(node)
                edits[lo] = (hi, [])
            sites.subtract(reads[key])
    return edits


def copies(root, words, widths, log):
    """Adjacent nonblocking copies, equal element widths and disjoint simple LHSs."""
    changes = {}

    def visit(n):
        if not isinstance(n, syn.BlockStatementSyntax) or n.begin.rawText != "begin":
            return
        run = []

        def flush():
            if len(run) >= 2:
                targets = ",".join(x for _, x, _ in run)
                values = ",".join(x for _, _, x in run)
                body = f"always @(posedge c) {{{targets}}}<= {{"+values+"};"
                _, node, _ = reparse(body)
                clause = node.members[0].statement.statement
                changes[bounds(run[0][0])[0]] = (bounds(run[-1][0])[1], tokens(clause))
                log.append(dict(reason="parallel word", fields=[(x, y) for _, x, y in run]))
            run.clear()

        for stmt in n.items:
            if isinstance(stmt, syn.ExpressionStatementSyntax):
                match = re.fullmatch(r"(\w+)<=(\w+);", join(tokens(stmt)))
                if match and match[1] in widths and widths[match[1]] == widths.get(match[2]):
                    if any(dst == match[1] for _, dst, _ in run):
                        flush()
                    run.append((stmt, match[1], match[2]))
                    continue
            flush()
        flush()

    root.visit(visit)
    return changes


def combine(node, words, private, ports, log):
    """Only private, flat, unambiguous declarations supply widths for tuples."""
    tree = None
    changes = closed_values(node, words, private, log)
    if changes:
        tree, node, words = rewrite(words, changes)
    widths = {p["name"]: p["bits"] for p in ports
              if not p["signed"] and p["four_state"] and re.fullmatch(r"(?:\[\d+\])?", p["shape"])}

    def collect(n):
        if isinstance(n, syn.DataDeclarationSyntax):
            match = re.fullmatch(r"(?:reg|logic)(?:\[(\d+):0\])?\s*([\w,'=]+);", join(tokens(n)))
            if match:
                for part in match[2].split(","):
                    key = part.split("=")[0]
                    if key in private:
                        widths[key] = int(match[1] or 0) + 1

    node.visit(collect)
    edits = copies(node, words, widths, log)
    if edits:
        tree, node, words = rewrite(words, edits)
    return tree, node, words


def local_constants(c, inst, buf, cut, log):
    """Replace unambiguously signed int constants. Leave explicit sizing elsewhere."""
    from pyslang import ast
    from ._effects_sv import MAX_VISITS, Word, require
    choices, protected, seen = defaultdict(set), set(), 0

    def visit(n):
        nonlocal seen
        seen += 1
        require(seen <= MAX_VISITS, "constant budget")
        if isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and n.isUninstantiated:
            return ast.VisitAction.Skip
        if isinstance(n, ast.HierarchicalValueExpression):
            protected.add(n.symbol.name)
        if isinstance(n, ast.NamedValueExpression) and isinstance(n.symbol, ast.ParameterSymbol):
            if n.sourceRange.start.buffer != buf or not n.syntax or n.syntax.kind.name != "IdentifierName":
                return
            p = n.symbol
            val = None
            if (p.type.isIntegral and p.type.isSigned and p.type.bitWidth == 32
                    and n.constant is not None and not n.constant.value.hasUnknown
                    and 0 <= int(n.constant.value) < 2**31 and n.type.isSigned and n.type.bitWidth == 32):
                val = str(int(n.constant.value))
            choices[n.sourceRange.start.offset, p.name].add(val)

    c.getRoot().visit(visit)
    out = []
    for w in cut:
        vals = choices.get((w.pos, w.text), ())
        if len(vals) == 1 and None not in vals and w.kind == "Identifier":
            value = next(iter(vals))
            log.append(dict(reason="signed int parameter", before=w.text, after=value, start_byte=w.pos))
            out.append(Word(value, "IntegerLiteral", w.pos))
        else:
            out.append(w)
    for p in inst.body.parameters:
        if isinstance(p, ast.ParameterSymbol) and not p.isLocalParam:
            protected.add(p.name)
    return out, protected


def unused_constants(node, words, protected, log):
    """Remove only unreferenced private arithmetic localparams (including chains)."""
    candidates, edits = [], {}
    counts = Counter(w.text for w in words if w.kind == "Identifier")

    def visit(n):
        if n.kind.name == "ParameterDeclarationStatement":
            seq = tokens(n)
            if (len(seq) == 6 and seq[0].text == "localparam" and seq[1].text == "int"
                    and seq[2].kind == "Identifier" and seq[3].text == "="
                    and seq[4].kind in ("IntegerLiteral", "StringLiteral")
                    and seq[2].text not in protected and counts[seq[2].text] == 1):
                edits[bounds(n)[0]] = (bounds(n)[1], [])
                log.append(dict(reason="unused int localparam", name=seq[2].text))
            if (len(seq) >= 5 and seq[0].text in ("localparam", "parameter") and seq[1].kind == "Identifier"
                    and seq[2].text == "=" and seq[1].text not in protected
                    and all(x.kind in ("Identifier", "IntegerLiteral") or x.text in
                            ("+", "-", "*", "/", "?", ":", "<<", ">>", "(", ")", ">", "<", "$clog2") for x in seq[3:-1])
                    and not any(a.kind == "Identifier" and b.text == "(" for a,b in zip(seq,seq[1:]))):
                candidates.append((n, seq))
        elif isinstance(n, syn.GenerateRegionSyntax) and n.members:
            first, last = tokens(n)[0], tokens(n)[-1]
            if first.text == "generate" and last.text == "endgenerate":
                edits[first.pos] = (first.pos+1, [])
                edits[last.pos] = (last.pos+1, [])
        elif n.kind.name == "InitialBlock" and join(tokens(n)) == "initial begin end":
            edits[bounds(n)[0]] = (bounds(n)[1], [])

    node.visit(visit)
    for n, seq in reversed(candidates):
        if counts[seq[1].text] == 1:
            edits[bounds(n)[0]] = (bounds(n)[1], [])
            counts.subtract(w.text for w in seq if w.kind == "Identifier")
            log.append(dict(reason="unused localparam", name=seq[1].text))
    return edits
