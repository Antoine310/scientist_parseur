"""Independent visitor for the processed token stream and multiset of elaborated syntax links."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import FAMILIES, digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel


def reference(design, root: Path, ref: dict) -> dict:
    from pyslang import ast, parsing
    frontend, compilation, _ = elaborate(design)
    m = frontend.sourceManager
    sources = {(root/name).resolve(): i for i, name in enumerate(ref["files"])}
    buffers, indices, events = {}, {}, []
    kinds = Counter()

    def file_id(loc):
        if loc.buffer not in buffers:
            path = Path(m.getFullPath(loc.buffer)).resolve()
            buffers[loc.buffer] = sources.get(path)
        return buffers[loc.buffer]

    def offset(loc):
        if m.isFileLoc(loc) and file_id(loc) is not None:
            return [file_id(loc), loc.offset]
        return None

    def add(part):
        kind = part.kind.name
        require(len(events) < 4_000_000, "reference budget")
        if isinstance(part, parsing.Token):
            require(not part.isMissing, "missing lexical token")
            loc = part.location
            if not part.rawText:
                events.append([kind, "", "empty", None, None])
            elif m.isMacroLoc(loc):
                events.append([kind, part.rawText, "macro", offset(m.getFullyOriginalLoc(loc)),
                               offset(m.getFullyExpandedLoc(loc))])
            else:
                events.append([kind, part.rawText, "file", offset(loc), None])
        else:
            require(part not in indices, "shared syntax node")
            i = len(indices)
            indices[part] = i
            events.append([kind, None if part.parent is None else indices[part.parent]])
            kinds[kind] += 1

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(add)

    links = Counter()

    def key(node, family):
        syntax = getattr(node, "syntax", None)
        target = indices.get(syntax, -1) if syntax is not None else -2
        if node is None:
            at = None
        else:
            loc = node.location if isinstance(node, ast.Symbol) else getattr(
                getattr(node, "sourceRange", None), "start", None)
            at = [file_id(loc), m.getLineNumber(loc), m.getColumnNumber(loc)] if (
                loc is not None and m.isFileLoc(loc)) else None
        links[digest([family, at, target])] += 1

    def walk(node):
        if isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and node.isUninstantiated:
            return ast.VisitAction.Skip
        kind = node.kind.name
        family = FAMILIES.get(kind, "outside/"+kind)
        if isinstance(node, ast.GenerateBlockSymbol):
            if node.branchKind.name == "LoopIteration":
                family = "generate_iteration"
            for expr in (node.conditionExpression, *node.caseItemExpressions):
                if expr is not None:
                    expr.visit(walk)
        if isinstance(node, ast.GenerateBlockArraySymbol):
            for expr in (node.initialExpression, node.stopExpression, node.iterExpression):
                if expr is not None:
                    expr.visit(walk)
        key(node, family)
        if isinstance(node, ast.InstanceSymbol):
            for port in node.portConnections:
                key(port.expression, "connection")

    compilation.getRoot().topInstances[0].visit(walk)
    return dict(nodes=len(indices), tokens=len(events)-len(indices), kinds=dict(kinds),
                traversal=digest(events), linked=sum(links.values()), associations=digest(links))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    root = Path(root).resolve()
    design, ref, _, _ = panel(Path(reports), root, stem)
    data = reference(design, root, ref)
    with Path(target).open("xb") as f:
        f.write(encode(data))
    print(stem, digest(data), len(data["kinds"]), data["nodes"], data["tokens"], data["linked"])
