"""Locate non-family visits and raw positions without claiming activity or support."""
from collections import Counter, defaultdict
from pathlib import Path

from .completeness_reference import FAMILIES, digest
from .native_census import active_instances, MAX_VISITS
from .native_hierarchy import elaborate
from .native_ledger import require
from .raw_anchors import lex, source_bytes
from .runner import fingerprint


def physical_map(root: Path, ref: dict, inventory: dict, starts: dict) -> list:
    """One code per raw lexer start. Repeated includes share physical coordinates."""
    result = []
    require([r["name"] for r in inventory["files"]] == ref["files"], "source inventory")
    for idx, record in enumerate(inventory["files"]):
        name = record["name"]
        raw = source_bytes(root, name, ref["configuration"]["files"][name])
        stream, diagnostics = lex(raw)
        mask = record["mask"]
        require(not diagnostics and len(stream) == len(mask) == record["tokens"]
                and set(mask) <= set("01234567") and digest(list(map(int, mask))) == record["mask_sha256"], "changed physical mask")
        # H21 mask and this independent syntax flag remain separate bit planes.
        offsets = starts.get(idx, set())
        flags = "".join("1" if pos in offsets else "0" for pos, _, _ in stream.values())
        counts = Counter(m + s for m, s in zip(mask, flags))
        result.append(dict(name=name, syntax_starts=flags, counts=dict(counts),
                           unmatched_syntax=len(offsets - {p for p, _, _ in stream.values()})))
    return result


def survey(design, root: Path, ref: dict, inventory: dict) -> dict:
    from pyslang import ast
    from pyslang.parsing import Token
    frontend, compilation, original = elaborate(design)
    manager = frontend.sourceManager
    instances, raw = active_instances(compilation.getRoot().topInstances[0])
    require(instances.keys() == ref["instances"].keys() and raw == ref["raw_kinds"], "top drift")
    files = {f: i for i, f in enumerate(ref["files"])}
    buffers, starts = {}, defaultdict(set)
    budget = 5_000_000

    def index(loc):
        if loc.buffer not in buffers:
            file = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(root).as_posix()
            buffers[loc.buffer] = files[file]
        return buffers[loc.buffer]

    def position(node):
        if not isinstance(node, ast.Symbol) and not hasattr(node, "sourceRange"):
            return None
        loc = node.location if isinstance(node, ast.Symbol) else node.sourceRange.start
        if manager.isFileLoc(loc):
            return [index(loc), manager.getLineNumber(loc), manager.getColumnNumber(loc)]
        return None

    def mark(token):
        nonlocal budget
        budget -= 1
        require(budget >= 0, "syntax budget")
        if (isinstance(token, Token) and token.rawText and not token.isMissing
                and manager.isFileLoc(token.location)):
            starts[index(token.location)].add(token.location.offset)

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(mark)

    common, extras = Counter(), Counter()
    outside, visits = {}, 0

    def walk(node, role="body"):
        nonlocal visits
        visits += 1
        require(visits <= MAX_VISITS, "survey budget")
        if isinstance(node, ast.InstanceSymbol):
            return ast.VisitAction.Skip
        if isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and node.isUninstantiated:
            return ast.VisitAction.Skip
        kind = node.kind.name
        counts = extras if role in ("generate_test", "loop_control") else common
        counts[kind] += 1
        if kind not in FAMILIES:
            syntax = getattr(node, "syntax", None)
            rows.append([kind, role, position(node), syntax.kind.name if syntax is not None else None])
        if isinstance(node, ast.GenerateBlockSymbol):
            for expr in (node.conditionExpression, *node.caseItemExpressions):
                if expr is not None:
                    expr.visit(lambda child: walk(child, "generate_test"))
        if isinstance(node, ast.GenerateBlockArraySymbol):
            for expr in (node.initialExpression, node.stopExpression, node.iterExpression):
                if expr is not None:
                    expr.visit(lambda child: walk(child, "loop_control"))

    for name, instance in sorted(instances.items()):
        rows = []
        common["Instance"] += 1
        instance.body.visit(walk)
        for port in instance.portConnections:
            if port.expression is not None:
                port.expression.visit(lambda child: walk(child, "actual"))
        outside[name] = rows
    require(common == raw and extras == ref["additional_kinds"], "survey traversal")
    require(Counter(row[0] for group in outside.values() for row in group) ==
            inventory["outside_family"], "unclassified population")
    require(fingerprint(design) == original, "source changed")
    return dict(outside=outside, files=physical_map(root, ref, inventory, starts))
