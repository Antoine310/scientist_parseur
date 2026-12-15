"""Conditional execution order restricted to adjacent blocking siblings."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations

from .native_census import census
from .native_ledger import require
from .raw_anchors import lex, source_bytes


def decision(a, b, guards, adjacent, operators):
    conflict = sorted(k for k in guards.get(a, {}) if k in guards.get(b, {})
                      and guards[a][k] != guards[b][k])
    if conflict:
        require((a, b) not in adjacent and (b, a) not in adjacent, "conflicting receipts")
        return "opposite_arms", conflict
    if operators[a] == operators[b] == "=":
        if (a, b) in adjacent:
            return "blocking_order", [a, b]
        if (b, a) in adjacent:
            return "blocking_order", [b, a]
    return "unknown", []


def build(design, root, ref, writes, processes, chains, scopes):
    from pyslang import ast
    ids = {k: ref[k] for k in ("configuration_id", "population_sha256")}
    require(all(report[k] == v for report in (writes, processes, chains, scopes)
                for k, v in ids.items()), "population")
    slots, pairs = {}, []
    neighbors = defaultdict(set)
    budget = 2000000

    def observe(path, slot, family, node):
        if family == "process":
            def mark(child):
                nonlocal budget
                budget -= 1
                require(budget >= 0, "statement budget")
                if (isinstance(child, ast.BlockStatement) and child.blockKind.name == "Sequential"
                        and isinstance(child.body, ast.StatementList)):
                    statements = list(child.body.list)
                    for left, right in zip(statements, statements[1:]):
                        if all(isinstance(s, ast.ExpressionStatement) and isinstance(s.expr, ast.AssignmentExpression)
                               for s in (left, right)):
                            pairs.append((left.expr, right.expr))
            node.body.visit(mark)
        if family == "assignment":
            slots[node] = slot
        if slot+1 == len(ref["instances"][path]["sites"]):
            for left, right in pairs:
                neighbors[path].add((slots[left], slots[right]))
            slots.clear()
            pairs.clear()

    require(census(design, root, observe=observe) == ref, "changed traversal")

    @lru_cache(maxsize=12)
    def positions(i):
        name = ref["files"][i]
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        tokens, diagnostics = lex(raw)
        require(not diagnostics, "lexer diagnostics")
        return raw, tokens

    rows, counts = [], Counter()
    for path, block in chains["items"].items():
        facts = {r["slot"]: r for r in writes["items"][path] if r["status"] == "matched"}
        operators = {s: r["operator"] for s, r in facts.items()}
        owners = dict(processes["relations"].get(path, []))
        groups, guards = defaultdict(list), defaultdict(dict)
        for i, j, side in block["guards"]:
            guards[i][j] = side
        for row in scopes["items"].get(path, []):
            if row["status"] == "resolved":
                guards[row["slot"]].update(row["links"])
        for i, symbol in block["targets"]:
            if owners.get(i) is not None:
                groups[owners[i], symbol].append(i)
        for (owner, target), sites in groups.items():
            for a, b in combinations(sorted(sites), 2):
                require(len(rows) < 500000, "pair budget")
                status, evidence = decision(a, b, guards, neighbors[path], operators)
                if status == "blocking_order":
                    first, last = evidence
                    end, start = facts[first]["span"][1], facts[last]["span"][0]
                    if end[0] != start[0] or end >= start:
                        status, evidence = "unknown", []
                    else:
                        raw, tokens = positions(end[0])
                        pos, _, word = tokens[tuple(end[1:])]
                        stop = tokens[tuple(start[1:])][0]
                        if raw[pos+len(word.encode()):stop].strip() != b";":
                            status, evidence = "unknown", []
                counts[status] += 1
                rows.append(dict(instance=path, process=owner, symbol=target, sites=[a, b],
                                 status=status, evidence=evidence))
    return dict(schema="native_local_precedence_v1", **ids, items=rows, totals=dict(counts))
