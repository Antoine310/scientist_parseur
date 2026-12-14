"""Reachability through package symbols exposed by native Slang visits."""
from collections import Counter, deque
from pathlib import Path

from .native_census import MAX_VISITS, active_instances, census
from .native_hierarchy import elaborate
from .runner import fingerprint


def packages(design, root, reference, *, inspect_types=None):
    from pyslang import ast
    if census(design, root) != reference:
        raise ValueError("unmatched package census")
    frontend, compilation, original = elaborate(design)
    manager = frontend.sourceManager
    top, = compilation.getRoot().topInstances
    instances, raw = active_instances(top)
    if raw != reference["raw_kinds"] or original != reference["source_fingerprint"]:
        raise ValueError("unmatched package design")

    def anchor(x):
        loc = x.location if isinstance(x, ast.Symbol) else x.sourceRange.start
        if not manager.isFileLoc(loc):
            return None
        name = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(Path(root).resolve()).as_posix()
        return [reference["files"].index(name), manager.getLineNumber(loc), manager.getColumnNumber(loc)]

    catalog = {}
    for package in compilation.getPackages():
        if package.name == "std":
            continue
        for symbol in package:
            if isinstance(symbol, (ast.ParameterSymbol, ast.SubroutineSymbol, ast.TypeAliasType)):
                catalog[symbol] = package.name
                if isinstance(symbol, ast.TypeAliasType) and symbol.canonicalType.isEnum:
                    for member in symbol.canonicalType:
                        if isinstance(member, ast.EnumValueSymbol):
                            catalog.setdefault(member, package.name)
    declarations, uses, edges = {}, [], []
    queue = deque()
    known = {}
    counts = Counter()
    budget = MAX_VISITS

    def register(target):
        name = target.hierarchicalPath
        if not name or known.setdefault(name, target) != target:
            raise ValueError("ambiguous package identity")
        if name not in declarations:
            declarations[name] = dict(package=catalog[target], kind=target.kind.name,
                                      source=anchor(target))
            queue.append(target)
        return name

    def scan(node):
        nonlocal budget, ordinal
        budget -= 1
        if budget < 0:
            raise ValueError("package visit budget")
        if isinstance(node, ast.InstanceSymbol):
            return ast.VisitAction.Skip
        if isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and node.isUninstantiated:
            return ast.VisitAction.Skip
        ordinal += 1
        if owner is None:
            counts[node.kind.name] += 1
        for attr in ("symbol", "subroutine", "type"):
            target = getattr(node, attr, None)
            if not isinstance(target, ast.Symbol) or target not in catalog:
                continue
            row = dict(target=register(target), role=attr, source=anchor(node), ordinal=ordinal)
            if owner is None:
                uses.append(dict(instance=path, **row))
            else:
                edges.append(dict(owner=owner, **row))

    owner = None
    for path, instance in sorted(instances.items()):
        ordinal = -1
        counts["Instance"] += 1
        instance.body.visit(scan)
        for connection in instance.portConnections:
            if connection.expression is not None:
                connection.expression.visit(scan)
    if counts != raw:
        raise ValueError("different instance visits")
    while queue:
        symbol = queue.popleft()
        owner, ordinal = symbol.hierarchicalPath, -1
        symbol.visit(scan)
    if inspect_types is not None:
        inspect_types(catalog, known, anchor)
    if fingerprint(design) != original:
        raise ValueError("changed package design")
    return dict(schema="native_package_references_v1", configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], declarations=declarations,
                uses=uses, edges=edges)
