"""Local symbol references and enclosing if arms. No execution order."""
from collections import Counter, defaultdict

from .native_census import census
from .native_ledger import require


def connect(targets: dict[int, int], reads: dict[int, list[int]]) -> tuple[list, int]:
    writers = defaultdict(list)
    for slot, symbol in targets.items():
        writers[symbol].append(slot)
    parents, children = defaultdict(set), defaultdict(set)
    edges = []
    for end, symbols in reads.items():
        for symbol in set(symbols):
            for start in writers.get(symbol, ()):
                require(len(edges) < 500000, "edge budget")
                edges.append([start, end])
                if start != end:
                    parents[end].add(start)
                    children[start].add(end)
    paths = sum(len(prev)*len(children[mid])-len(prev & children[mid])
                for mid, prev in parents.items())
    return sorted(edges), paths


def contains(action: list, span: list) -> bool:
    return action[0] <= span[0] <= span[1] <= action[1] and action[0][0] == action[1][0]


def build(design, root, reference, writes, branches):
    from pyslang import ast
    ids = {k: reference[k] for k in ("configuration_id", "population_sha256")}
    for report in (writes, branches):
        require(all(report[k] == v for k, v in ids.items()), "population mismatch")
    for path, block in reference["instances"].items():
        for report, family in ((writes, "assignment"), (branches, "conditional")):
            expected = [i for i, site in enumerate(block["sites"]) if site[0] == family]
            observed = [r["slot"] for r in report["items"].get(path, [])
                        if block["sites"][r["slot"]][0] == family]
            require(expected == observed, "missing or reordered receipts")
    totals, result = Counter(), {}
    symbols, pending, arms, owners = {}, {}, [], defaultdict(list)
    budget = 5000000

    def spend():
        nonlocal budget
        budget -= 1
        require(budget >= 0, "subtree budget")

    def finish(path):
        targets, reads, guards, missing = {}, {}, [], []
        for slot, (node, target, refs) in pending.items():
            span = physical[slot]["span"]
            if target in symbols:
                targets[slot] = symbols[target]
            reads[slot] = sorted({symbols[s] for s in refs if s in symbols})
            expected = []
            for branch, side, action in arms:
                spend()
                if contains(action, span):
                    expected.append((branch, side))
            actual = sorted(owners.get(node, ()))
            if sorted(expected) == actual:
                guards.extend([slot, *arm] for arm in actual)
            else:
                missing.append([slot, expected, actual])
        edges, paths = connect(targets, reads)
        totals.update(body=len(reads), targets=len(targets), edges=len(edges), paths=paths,
                      guarded=len({g[0] for g in guards}), links=len(guards), disagreements=len(missing))
        if pending:
            result[path] = dict(targets=sorted(targets.items()), reads=sorted(reads.items()),
                                edges=edges, paths=paths, guards=guards, disagreements=missing)
        symbols.clear()
        pending.clear()
        arms.clear()
        owners.clear()

    current = None
    physical, choices = {}, {}

    def visit(path, slot, family, node):
        nonlocal current, physical, choices
        if current != path:
            require(current is None, "unfinished instance")
            current = path
            physical, choices = ({r["slot"]: r for r in report["items"].get(path, [])
                                  if r["status"] == "matched"} for report in (writes, branches))
        if family in ("net", "variable"):
            require(node not in symbols, "duplicate declaration")
            symbols[node] = slot
        if family == "assignment":
            totals["assignments"] += 1
            if slot not in physical:
                totals["unmatched"] += 1
            elif reference["instances"][path]["sites"][slot][1] != "body":
                totals["outside_body"] += 1
            else:
                refs = []

                def collect(child):
                    spend()
                    if isinstance(child, ast.NamedValueExpression) and not child.hasHierarchicalReference:
                        refs.append(child.symbol)

                node.right.visit(collect)
                lhs = node.left
                target = (lhs.symbol if isinstance(lhs, ast.NamedValueExpression)
                          and not lhs.hasHierarchicalReference else None)
                pending[slot] = (node, target, refs)
        if family == "conditional" and slot in choices:
            for side, stmt in (("yes", node.ifTrue), ("no", node.ifFalse)):
                if stmt is not None:
                    arms.append((slot, side, choices[slot][side]))

                    def mark(child):
                        spend()
                        if isinstance(child, ast.AssignmentExpression):
                            owners[child].append((slot, side))

                    stmt.visit(mark)

        # Resolve all bindings while the native compilation still owns the nodes.
        if slot + 1 == len(reference["instances"][path]["sites"]):
            finish(path)
            current = None

    require(census(design, root, observe=visit) == reference, "changed census")
    require(current is None, "incomplete final instance")
    require(totals["assignments"] == totals["body"] + totals["unmatched"] + totals["outside_body"],
            "assignment partition")
    return dict(schema="native_chains_v1", **ids, totals=dict(totals), items=result)
