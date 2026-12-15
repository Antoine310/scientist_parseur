"""Physical source receipts for complete syntax token sequences."""
from collections import Counter, defaultdict
from functools import lru_cache

from .completeness_reference import digest
from .native_census import census
from .raw_anchors import lex, source_bytes


class Refused(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def bounds(syntax, locate):
    start = locate(syntax.getFirstToken().location)
    end = locate(syntax.getLastToken().location)
    require(start and end and start[0] == end[0] and start <= end, "nonphysical_bounds")
    return [start, end]


def project(design, root, reference, families, describe, schema, *, observe=None, observe_source=None):
    from pyslang.parsing import Token
    rows = defaultdict(list)
    budget = 5000000

    @lru_cache(maxsize=12)
    def physical(file):
        name = reference["files"][file]
        raw = source_bytes(root, name, reference["configuration"]["files"][name])
        tokens, diagnostics = lex(raw)
        if diagnostics:
            raise ValueError("physical lexical diagnostics")
        return {key: i for i, key in enumerate(tokens)}, [(key, v[2]) for key, v in tokens.items()]

    def visit(path, slot, family, node, locate):
        nonlocal budget
        if observe is not None:
            observe(path, slot, family, node)
        if family not in families:
            return
        row = dict(slot=slot)
        rows[path].append(row)
        try:
            syntax = node.syntax
            require(syntax is not None, "no_syntax")
            while syntax.kind.name == "ParenthesizedExpression":
                syntax = syntax.expression
            detail = describe(family, node, syntax, locate)
            start, end = bounds(syntax, locate)
            indices, stream = physical(start[0])
            require(tuple(start[1:]) in indices and tuple(end[1:]) in indices, "missing_token")
            a, b = indices[tuple(start[1:])], indices[tuple(end[1:])]
            require(0 <= b-a < 65536, "span_size")
            observed = []

            def collect(t):
                nonlocal budget
                if isinstance(t, Token):
                    budget -= 1
                    if budget < 0:
                        raise ValueError("span traversal budget")
                    loc = locate(t.location)
                    require(loc and loc[0] == start[0] and not t.isMissing, "nonphysical_token")
                    observed.append((tuple(loc[1:]), t.rawText))

            syntax.visit(collect)
            require(observed == stream[a:b+1], "different_token_stream")
            row.update(status="matched", span=[start, end], tokens=len(observed),
                       tokens_sha256=digest([t for _, t in observed]), **detail)
        except Refused as exc:
            row.update(status=str(exc))

    if census(design, root, observe_location=visit, observe_source=observe_source) != reference:
        raise ValueError("changed span census")
    return dict(schema=schema, configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], items=dict(rows),
                totals=dict(Counter(r["status"] for group in rows.values() for r in group)))


def assignment(family, node, syntax, locate):
    require(not node.isCompound, "compound")
    require(node.timingControl is None, "timed")
    require(syntax.kind.name in ("AssignmentExpression", "NonblockingAssignmentExpression"), "adapter")
    token = syntax.operatorToken
    require(token.rawText == ("<=" if node.isNonBlocking else "="), "operator_disagreement")
    left, right = bounds(syntax.left, locate), bounds(syntax.right, locate)
    op = locate(token.location)
    require(op and left[0][0] == op[0] == right[0][0] and left[1] < op < right[0], "operand_order")
    require(locate(node.left.sourceRange.start) == left[0] and
            locate(node.right.sourceRange.start) == right[0], "operand_origin")
    return dict(operator=token.rawText, location=op, left=left, right=right,
                left_kind=node.left.kind.name, right_kind=node.right.kind.name)
