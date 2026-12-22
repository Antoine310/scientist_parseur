"""Measure each subtree length with an independent visit before testing the interval index."""
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.native_ledger import require
from scripts.h19_oracle import panel


def intervals(design) -> str:
    from pyslang.parsing import Token
    frontend, compilation, _ = elaborate(design)
    cursor, ranges = 0, []
    budget = 60_000_000

    def observe(node):
        nonlocal cursor
        if isinstance(node, Token):
            cursor += 1
            return
        size = 0

        def count(part):
            nonlocal size, budget
            budget -= 1
            require(budget >= 0, "subtree witness budget")
            if isinstance(part, Token):
                size += 1

        node.visit(count)
        ranges.append([cursor, cursor+size])

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(observe)
    return digest(ranges)


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    design, _, _, _ = panel(Path(reports), Path(root).resolve(), stem)
    print(stem, intervals(design))
