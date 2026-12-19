"""Bounded per-instance native census, separate from serialized coverage v1."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .completeness_reference import FAMILIES, digest
from .instance_identity import MAX_INSTANCES
from .native_hierarchy import elaborate, SLANG_VERSION
from .runner import fingerprint

MAX_VISITS = 2_000_000
MAX_SITES = 500_000


def active_instances(top):
    from pyslang import ast
    instances, raw = {}, Counter()
    visits = 0

    def visit(node):
        nonlocal visits
        visits += 1
        if visits > MAX_VISITS:
            raise ValueError("native visit budget")
        if isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and node.isUninstantiated:
            return ast.VisitAction.Skip
        raw[node.kind.name] += 1
        if isinstance(node, ast.InstanceSymbol):
            path = node.hierarchicalPath
            if (not path or path in instances or node.body.isUninstantiated
                    or len(instances) >= MAX_INSTANCES):
                raise ValueError("invalid or excessive native instances")
            instances[path] = node

    top.visit(visit)
    return instances, raw


def reconcile(raw, bodies):
    if raw != bodies:
        raise ValueError("native traversals disagree")


def census(design, root, *, observe=None, observe_location=None, observe_source=None,
           observe_trees=None, observe_other=None):
    frontend, compilation, original = elaborate(design)
    from pyslang import ast, BufferKind
    top, = compilation.getRoot().topInstances
    instances, raw = active_instances(top)
    manager = frontend.sourceManager
    root = Path(root).resolve()

    def relative(path):
        return Path(path).resolve().relative_to(root).as_posix()

    sources = [relative(p) for p in design.sources]
    files = {name: sha256((root / name).read_bytes()).hexdigest() for name in sources}
    for buf in manager.getAllBuffers():
        if manager.getBufferKind(buf) == BufferKind.IncludeFile:
            name = relative(manager.getFullPath(buf))
            checksum = sha256(manager.getSourceText(buf).removesuffix("\0").encode()).hexdigest()
            if files.setdefault(name, checksum) != checksum or sha256((root / name).read_bytes()).hexdigest() != checksum:
                raise ValueError("include content mismatch")
    config = dict(top=design.top, frontend=SLANG_VERSION, sources=sources, defines=list(design.defines),
                  includes=[relative(p) for p in design.includes], files=files, instance_caching=False)
    names = sorted(files)
    buffers = {}

    def anchor(node):
        if node is None:
            return None
        loc = node.location if isinstance(node, ast.Symbol) else node.sourceRange.start
        return locate(loc)

    def locate(loc):
        if not manager.isFileLoc(loc):
            return None
        if loc.buffer not in buffers:
            name = relative(manager.getFullPath(loc.buffer))
            buffers[loc.buffer] = names.index(name)
        return [buffers[loc.buffer], manager.getLineNumber(loc), manager.getColumnNumber(loc)]

    if observe_trees is not None:
        observe_trees(compilation.getSyntaxTrees(), manager, names)

    records, bodies, extra, totals = {}, Counter(), Counter(), Counter()
    visits = sites = 0

    def emit(family, node, role):
        nonlocal sites
        sites += 1
        if sites > MAX_SITES:
            raise ValueError("native site budget")
        rows.append([family, role, anchor(node)])
        if observe is not None:
            observe(path, len(rows) - 1, family, node)
        if observe_location is not None:
            observe_location(path, len(rows) - 1, family, node, locate)
        if observe_source is not None:
            observe_source(path, len(rows) - 1, family, node, locate, manager)
        totals[family] += 1

    def visit(node, role="body"):
        nonlocal visits
        visits += 1
        if visits > MAX_VISITS:
            raise ValueError("native body budget")
        if isinstance(node, ast.InstanceSymbol):
            return ast.VisitAction.Skip
        if isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and node.isUninstantiated:
            return ast.VisitAction.Skip
        kind = node.kind.name
        counts = extra if role in ("generate_test", "loop_control") else bodies
        counts[kind] += 1
        if kind in FAMILIES:
            family = FAMILIES[kind]
            if isinstance(node, ast.GenerateBlockSymbol) and node.branchKind.name == "LoopIteration":
                family = "generate_iteration"
            emit(family, node, role)
        elif observe_other is not None:
            observe_other(path, node, role)
        if isinstance(node, ast.GenerateBlockSymbol):
            for expr in (node.conditionExpression, *node.caseItemExpressions):
                if expr is not None:
                    expr.visit(lambda child: visit(child, "generate_test"))
        if isinstance(node, ast.GenerateBlockArraySymbol):
            for expr in (node.initialExpression, node.stopExpression, node.iterExpression):
                if expr is not None:
                    expr.visit(lambda child: visit(child, "loop_control"))

    for path, instance in sorted(instances.items()):
        rows = []
        bodies["Instance"] += 1
        emit("instance", instance, "instance")
        instance.body.visit(visit)
        for connection in instance.portConnections:
            expr = connection.expression
            emit("connection", expr, "connection")
            if expr is not None:
                expr.visit(lambda child: visit(child, "actual"))
        records[path] = dict(module=instance.definition.name, sites=rows)
    reconcile(raw, bodies)
    if fingerprint(design) != original:
        raise ValueError("changed native design")
    return dict(schema="native_instance_census_v1", configuration=config, configuration_id=digest(config),
                source_fingerprint=original, files=names, families=dict(totals), total=sites,
                raw_kinds=dict(raw), additional_kinds=dict(extra), instances=records,
                population_sha256=digest(records))
