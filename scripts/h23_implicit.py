"""Recount implicit identities from the top, independently of the link table."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel


def facts(design) -> dict:
    from pyslang import ast
    frontend, compilation, _ = elaborate(design)
    counts = Counter()

    def walk(n):
        if isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and n.isUninstantiated:
            return ast.VisitAction.Skip
        if isinstance(n, ast.GenerateBlockSymbol):
            for expr in (n.conditionExpression, *n.caseItemExpressions):
                if expr is not None:
                    expr.visit(walk)
        if isinstance(n, ast.GenerateBlockArraySymbol):
            for expr in (n.initialExpression, n.stopExpression, n.iterExpression):
                if expr is not None:
                    expr.visit(walk)
        if getattr(n, "syntax", None) is not None:
            return
        kind = n.kind.name
        if kind == "NamedValue":
            sym = n.symbol
            fact = ["name", sym.kind.name, sym.name, sym.hierarchicalPath]
        elif kind == "Instance":
            fact = ["instance", n.hierarchicalPath, n.definition.name]
        elif kind == "Call":
            fact = ["call", n.subroutineName, len(n.arguments)]
        elif kind == "BinaryOp":
            fact = ["binary_operator", n.op.name]
        elif kind == "Variable":
            fact = ["variable", n.name, int(n.flags)]
        else:
            return
        counts[tuple(fact)] += 1

    compilation.getRoot().topInstances[0].visit(walk)
    return dict(total=sum(counts.values()), identities=digest(sorted(counts.items())),
                classes=dict(Counter(f[0] for f in counts.elements())))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    design, _, _, _ = panel(Path(reports), Path(root).resolve(), stem)
    data = facts(design)
    with Path(target).open("xb") as f:
        f.write(encode(data))
    print(stem, digest(data), data["classes"])
