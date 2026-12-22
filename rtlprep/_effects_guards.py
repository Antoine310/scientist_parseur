"""Reversible local effect factoring and bounded hierarchical context."""
from __future__ import annotations

from collections import Counter, defaultdict
import re

from pyslang import ast

from ._effects_sv import MAX_BYTES, MAX_VISITS, bounds, join, require, tokens, truth

CONTEXT = "\nDEPENDENCY "
EFFECT = r"[a-zA-Z_]\w*(?:<=|=)(?:0|1|'0|'1);"
SEQUENCE = re.compile(r"(?<![\w.$])(?:" + EFFECT + r"){2,}")
GUARD = re.compile(r"\bif\(([^()\n;]{5,120})\)")


def factor(body, lines, log):
    """Contiguous exact subsequences. No reordering, hoisting or guard evaluation."""
    if '"' in body or "§" in body:
        return body
    for number in range(1, 17):
        hits = Counter()
        for seq in SEQUENCE.finditer(body):
            fields = re.findall(EFFECT, seq[0])
            for start in range(len(fields)):
                for end in range(start+2, min(len(fields), start+12)+1):
                    hits["".join(fields[start:end])] += 1
        for match in GUARD.finditer(body):
            hits[match[0]] += 1
        # The cost estimate includes definition, references and the new line.
        key = "§" + str(number)
        candidates = sorted(((len(s)*(k-1) - (k+1)*(len(key)+1) - 6, s)
                             for s,k in hits.items() if k >= 2), reverse=True)
        if not candidates or candidates[0][0] <= 0:
            break
        original = candidates[0][1]
        pattern = re.compile(r"(?<![\w.$])" + re.escape(original))
        new, count = pattern.subn(key + (";" if original.endswith(";") else ""), body)
        definition = f"{key}={original}"
        if len(new) + len(definition) + 1 >= len(body):
            break
        lines.append(definition)
        log.append(dict(reason="ordered substitution", key=key, expansion=original, count=count))
        body = new
    return body


def unfold(header: str, body: str) -> str:
    table = {}
    for line in header.splitlines():
        if line.startswith("§"):
            key, _, expansion = line.partition("=")
            require(re.fullmatch(r"§\d{1,2}", key) and key not in table and "§" not in expansion
                    and (SEQUENCE.fullmatch(expansion) or GUARD.fullmatch(expansion)), "bad effect group")
            table[key] = expansion
    if not table:
        return body
    require(len(body) <= MAX_BYTES and max(map(len, table.values())) < 4096, "effect group limit")
    size = len(body)

    def replace(m):
        nonlocal size
        key = m[0].removesuffix(";")
        size += len(table[key])
        require(size <= MAX_BYTES, "effect expansion limit")
        return table[key]

    return re.sub(r"§\d+;?", replace, body)


def conditions(inst, buf, cut, log):
    """Fold a neutral left constant only in a procedural if's boolean context."""
    sites = defaultdict(set)

    def visit(n):
        if isinstance(n, ast.InstanceSymbol) or (
                isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and n.isUninstantiated):
            return ast.VisitAction.Skip
        if not isinstance(n, ast.ConditionalStatement) or len(n.conditions) != 1:
            return
        e = n.conditions[0].expr
        if not (isinstance(e, ast.BinaryExpression) and e.syntax and e.right.syntax
                and e.syntax.sourceRange.start.buffer == buf and n.conditions[0].pattern is None):
            return
        neutral = {"LogicalAnd": True, "LogicalOr": False}.get(e.op.name)
        if neutral is not None:
            sites[bounds(e.syntax)].add(bounds(e.right.syntax) if truth(e.left) is neutral else None)

    inst.body.visit(visit)
    skip = {}
    for (lo, hi), values in sites.items():
        if len(values) == 1 and None not in values:
            left, right = next(iter(values))
            if lo < left < right <= hi:
                skip[lo] = (left, right, hi)
    result, until, tail = [], -1, None
    for w in cut:
        if w.pos < 0:
            result.append(w)
            continue
        if tail and w.pos >= tail[0]:
            until, tail = tail[1], None
        if w.pos < until:
            continue
        if w.pos in skip:
            until, right, hi = skip[w.pos]
            tail = right, hi
            log.append(dict(reason="neutral boolean guard", start_byte=w.pos, end_byte=hi))
            continue
        result.append(w)
    return result


def direct_children(inst):
    found, visits = [], 0

    def visit(n):
        nonlocal visits
        visits += 1
        require(visits <= MAX_VISITS, "dependency budget")
        if isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and n.isUninstantiated:
            return ast.VisitAction.Skip
        if isinstance(n, ast.InstanceSymbol):
            found.append(n)
            return ast.VisitAction.Skip

    inst.body.visit(visit)
    return found


def bindings(child):
    """Report elaborated formal-to-actual connections in the parent's original names."""
    pairs = []
    for pin in child.portConnections:
        expr = pin.expression
        if isinstance(expr, ast.AssignmentExpression):
            expr = expr.left
        actual = join(tokens(expr.syntax)) if expr is not None and expr.syntax else None
        pairs.append((pin.port.name, actual))
    return pairs
