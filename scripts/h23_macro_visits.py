"""Measure directives without a single direct file range by a separate visitor."""
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_hierarchy import elaborate
from scripts.h19_oracle import panel


def indirect(design, root: Path, files: list) -> list:
    from pyslang.parsing import Token
    frontend, compilation, _ = elaborate(design)
    sm = frontend.sourceManager
    rows = []

    def address(loc):
        if sm.isFileLoc(loc):
            file = Path(sm.getFullPath(loc.buffer)).resolve().relative_to(root)
            return [files.index(file.as_posix()), loc.offset]
        return None

    def observe(token):
        if not isinstance(token, Token):
            return
        for item in token.trivia:
            if item.kind.name == "Directive":
                node = item.syntax()
                a, b = node.sourceRange.start, node.sourceRange.end
                if not sm.isFileLoc(a) or a.buffer != b.buffer:
                    rows.append([node.kind.name, address(sm.getFullyOriginalLoc(a)),
                                 address(sm.getFullyExpandedLoc(a))])

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(observe)
    return rows


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    design, ref, _, _ = panel(Path(reports), Path(root).resolve(), stem)
    data = indirect(design, Path(root).resolve(), ref["files"])
    print(stem, len(data), digest(data))
