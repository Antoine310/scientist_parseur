"""Recount the pinned elaboration without using the per-instance site emitter."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import FAMILIES, digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import lex, source_bytes
from scripts.h19_oracle import panel


# Canonical portable results of the top-down pass, frozen before the crosswalk.
REFERENCE = {
    "cv32e40p": "89b52ed99229dfa00638c9dfbf6e89c81a6d6246dcaa242ba3c1683e2ce0897d",
    "cva6-rv64": "925d6313d41e8792a1e206cd6b10dab98ea51f20fca08508fa253203c86dfaab",
}


def compare_population(ref: dict, occurrences: Counter) -> None:
    """Compare multisets, including repeated locations and missing coordinates."""
    expected = Counter((family, tuple(at or ()))
                       for block in ref["instances"].values()
                       for family, _, at in block["sites"])
    require(expected == occurrences and sum(expected.values()) == ref["total"],
            "top traversal disagrees with census sites")


def recount(design, root: Path, ref: dict) -> dict:
    from pyslang import ast, BufferKind

    frontend, compilation, _ = elaborate(design)
    manager = frontend.sourceManager
    top, = compilation.getRoot().topInstances
    ids = {file: i for i, file in enumerate(ref["files"])}
    buffers = {}
    files = {path.resolve().relative_to(root).as_posix() for path in design.sources}
    for buf in manager.getAllBuffers():
        if manager.getBufferKind(buf) == BufferKind.IncludeFile:
            files.add(Path(manager.getFullPath(buf)).resolve().relative_to(root).as_posix())
    require(files == ids.keys(), "source or include inventory")

    def anchor(node):
        if node is None:
            return ()
        loc = node.location if isinstance(node, ast.Symbol) else node.sourceRange.start
        if not manager.isFileLoc(loc):
            return ()
        if loc.buffer not in buffers:
            file = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(root).as_posix()
            buffers[loc.buffer] = ids[file]
        return buffers[loc.buffer], manager.getLineNumber(loc), manager.getColumnNumber(loc)

    common, controls, occurrences, processes = Counter(), Counter(), Counter(), Counter()
    owners = {}
    visited = 0

    def visit(node, extra=False):
        nonlocal visited
        visited += 1
        require(visited <= 2_000_000, "top traversal budget")
        generate = isinstance(node, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol))
        if generate and node.isUninstantiated:
            return ast.VisitAction.Skip
        kind = node.kind.name
        counts = controls if extra else common
        counts[kind] += 1
        if isinstance(node, ast.InstanceSymbol):
            name = node.hierarchicalPath
            require(name not in owners, "duplicate owner")
            owners[name] = node.definition.name
            for port in node.portConnections:
                occurrences["connection", anchor(port.expression)] += 1
        if kind in FAMILIES:
            family = FAMILIES[kind]
            if kind == "GenerateBlock" and node.branchKind.name == "LoopIteration":
                family = "generate_iteration"
            occurrences[family, anchor(node)] += 1
            if family == "process":
                processes[node.procedureKind.name] += 1
        if generate:
            if isinstance(node, ast.GenerateBlockArraySymbol):
                extras = (node.initialExpression, node.stopExpression, node.iterExpression)
            else:
                extras = (node.conditionExpression, *node.caseItemExpressions)
            for expression in extras:
                if expression is not None:
                    expression.visit(lambda child: visit(child, True))

    top.visit(visit)
    require(owners == {o: block["module"] for o, block in ref["instances"].items()}, "owner inventory")
    require(common == ref["raw_kinds"] and controls == ref["additional_kinds"], "callback inventory")
    compare_population(ref, occurrences)
    unclassified = {k: v for k, v in (common+controls).items() if k not in FAMILIES}
    return dict(instances=len(owners), sites=sum(occurrences.values()), processes=dict(processes),
                multiplicities_sha256=digest(sorted(occurrences.items())), outside_family=unclassified)


def reference(reports: Path, root: Path, stem: str) -> dict:
    design, ref, _, _ = panel(reports, root, stem)
    physical = []
    for name in ref["files"]:
        checksum = ref["configuration"]["files"][name]
        buf = source_bytes(root, name, checksum)
        tokens, diag = lex(buf)
        require(not diag, "lexer diagnostics")
        physical.append(dict(name=name, bytes=len(buf), sha256=checksum, tokens=len(tokens),
                             tokens_sha256=digest(list(tokens.items()))))
    return dict(configuration_id=ref["configuration_id"], population_sha256=ref["population_sha256"],
                files=physical, tokens=sum(row["tokens"] for row in physical),
                elaborated=recount(design, root, ref), families=ref["families"])


if __name__ == "__main__":
    reports, root, stem, target = sys.argv[1:]
    result = reference(Path(reports), Path(root).resolve(), stem)
    require(digest(result) == REFERENCE[stem], "reference drift")
    with Path(target).open("x") as f:
        json.dump(result, f, sort_keys=True)
    print(stem, digest(result), result["tokens"], result["elaborated"]["sites"])
