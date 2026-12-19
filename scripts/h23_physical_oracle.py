"""Rebuild raw H21 positions from the two pinned tops, without H22 or the H23 views."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h22_inputs import PINS


def witness(design, root: Path, ref: dict, inventory: dict) -> list:
    from pyslang import BumpAllocator, Diagnostics, SourceManager, parsing
    # Raw offsets derived from a second lexer. Do not consume the H22 start flags.
    files = ref["files"]
    candidates = {}
    require(len(files) == len(inventory["files"]), "file population")
    for idx, info in enumerate(inventory["files"]):
        name = files[idx]
        path = (root/name).resolve()
        require(path.is_relative_to(root) and info["name"] == name, "raw file")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == ref["configuration"]["files"][name], "source drift")
        sm, alloc, diag = SourceManager(), BumpAllocator(), Diagnostics()
        buf = sm.assignText(raw.decode())
        lexer = parsing.Lexer(buf, alloc, diag, sm)
        for mask in info["mask"]:
            t = lexer.lex()
            p = t.location.offset
            require(t.rawText and raw.startswith(t.rawText.encode(), p), "raw token")
            if mask == "0":
                candidates[idx, p] = [idx, p, sm.getLineNumber(t.location), sm.getColumnNumber(t.location),
                                      t.kind.name, t.rawText]
        require(lexer.lex().kind.name == "EndOfFile" and not diag, "raw token population")
    frontend, compilation, _ = elaborate(design)
    manager = frontend.sourceManager
    indexes = {}
    direct, spelling, call = set(), set(), set()
    interior = defaultdict(set)
    directives = defaultdict(set)
    budget = 32_000_000

    def address(loc):
        if not manager.isFileLoc(loc):
            return None
        if loc.buffer not in indexes:
            path = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(root)
            indexes[loc.buffer] = files.index(path.as_posix())
        return indexes[loc.buffer], loc.offset

    def mark(token):
        nonlocal budget
        if not isinstance(token, parsing.Token):
            return
        loc = token.location
        if token.rawText:
            if manager.isFileLoc(loc):
                file, p = address(loc)
                direct.add((file, p))
                size = len(token.rawText.encode())
                budget -= size
                require(budget >= 0, "token range budget")
                for q in range(p+1, p+size):
                    if (file, q) in candidates:
                        interior[file, q].add((token.kind.name, p, p+size))
            else:
                spelling.add(address(manager.getFullyOriginalLoc(loc)))
                call.add(address(manager.getFullyExpandedLoc(loc)))
        for item in token.trivia:
            if item.kind != parsing.TriviaKind.Directive:
                continue
            node = item.syntax()
            start, end = node.sourceRange.start, node.sourceRange.end
            if start.buffer != end.buffer or not manager.isFileLoc(start):
                continue
            file, p = address(start)
            budget -= end.offset - p
            require(budget >= 0 and end.offset >= p, "directive range budget")
            for q in range(p, end.offset):
                if (file, q) in candidates:
                    directives[file, q].add((node.kind.name, p, end.offset))

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(mark)
    return [row + [sorted(interior[key]), key in spelling, key in call, sorted(directives[key])]
            for key, row in sorted(candidates.items()) if key not in direct]


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    design, ref, _, _ = panel(Path(reports), Path(root).resolve(), stem)
    data = (Path(folder)/"561.json").read_bytes()
    require(sha256(data).hexdigest() == PINS[stem][0], "changed H21")
    rows = witness(design, Path(root).resolve(), ref, json.loads(data))
    with Path(target).open("xb") as f:
        f.write(encode(rows))
    print(stem, len(rows), digest(rows), Counter(tuple(map(bool, r[6:])) for r in rows))
    print(Counter(kind for r in rows for kind, _, _ in r[9]))
