"""Physical spellings for previously refused body assignments."""
from collections import Counter
from functools import lru_cache

from .native_census import census
from .native_ledger import keyed, require
from .native_spans import Refused, require as check
from .raw_anchors import lex, source_bytes

COMPOUND = {"+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", "<<<=", ">>>="}


def verify_words(raw: bytes, starts: list, stream: dict, words: list) -> str:
    check(bool(words), "empty")
    first = words[0][0][0]
    previous = -1
    for (file, line, col), text in words:
        check(file == first and 1 <= line <= len(starts) and col >= 1 and text, "coordinates")
        pos = starts[line-1]+col-1
        check(line == len(starts) or pos < starts[line], "column")
        check(pos >= previous and raw.startswith(text.encode(), pos), "physical_mismatch")
        previous = pos+len(text.encode())
    a, b = words[0][0][1:], words[-1][0][1:]
    physical = [(list(point), token[2]) for point, token in stream.items()
                if tuple(a) <= point <= tuple(b)]
    return "exact" if physical == [(list(loc[1:]), s) for loc, s in words] else "individual_tokens"


def build(design, root, reference, adapters):
    from pyslang.parsing import Token
    ids = {k: reference[k] for k in ("configuration_id", "population_sha256")}
    require(all(adapters[k] == v for k, v in ids.items()), "population")
    pending = keyed(r for r in adapters["items"] if r["status"] == "body_residual")
    rows = []
    budget = 2000000

    @lru_cache(maxsize=12)
    def source(i):
        name = reference["files"][i]
        raw = source_bytes(root, name, reference["configuration"]["files"][name])
        tokens, diagnostics = lex(raw)
        require(not diagnostics, "lexer diagnostics")
        return raw, [0]+[j+1 for j, b in enumerate(raw) if b == 10], tokens

    def visit(path, slot, family, node, locate):
        if (path, slot) not in pending:
            return
        old = pending.pop((path, slot))
        require(family == "assignment" and reference["instances"][path]["sites"][slot][1] == "body",
                "wrong assignment role")
        row = dict(instance=path, slot=slot, previous=old["reason"])
        rows.append(row)

        def words(syntax):
            result = []

            def collect(t):
                nonlocal budget
                if isinstance(t, Token):
                    budget -= 1
                    require(budget >= 0, "token budget")
                    loc = locate(t.location)
                    check(loc and not t.isMissing, "nonphysical")
                    result.append((loc, t.rawText))

            syntax.visit(collect)
            return result

        try:
            syntax = node.syntax
            check(syntax is not None, "no_syntax")
            while syntax.kind.name == "ParenthesizedExpression":
                syntax = syntax.expression
            check(all(hasattr(syntax, k) for k in ("left", "right", "operatorToken")), "shape")
            t = syntax.operatorToken
            op = t.rawText
            check(not t.isMissing and locate(t.location) and node.timingControl is None, "operator")
            check(op in COMPOUND if node.isCompound else op == ("<=" if node.isNonBlocking else "="),
                  "operation")
            left, right = words(syntax.left), words(syntax.right)
            sequence = left+[(locate(t.location), op)]+right
            check(left and right and sequence == words(syntax), "syntax_partition")
            status = verify_words(*source(sequence[0][0][0]), sequence)
            row.update(status=status, words=sequence, pivot=len(left))
        except Refused as exc:
            row.update(status="refused", reason=str(exc))

    require(census(design, root, observe_location=visit) == reference and not pending, "changed population")
    return dict(schema="native_written_operands_v1", **ids, items=rows,
                totals=dict(Counter(r["status"] for r in rows)))
