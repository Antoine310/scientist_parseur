"""Fresh elaboration and upward parent walks. No H23 representations are read here."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h22_inputs import PINS as H21
from scripts.h23_comb import PINS as COMB
from scripts.h23_oracle import witness


def context(design, root: Path, ref: dict) -> dict:
    from pyslang import ast, parsing
    # Number nodes with the native visitor. For each linked visit, walk UP
    # from that node and read the complete declaration through a new visitor.
    index, declarations, owners, compounds = {}, {}, {}, {}
    macros = []

    def register(trees, manager, files):
        cursor = 0
        by_path = {(root/name).resolve(): i for i, name in enumerate(files)}

        def physical(address):
            if manager.isFileLoc(address):
                path = Path(manager.getFullPath(address.buffer)).resolve()
                return [by_path[path], address.offset]
            return None

        def inspect(part):
            nonlocal cursor
            if isinstance(part, parsing.Token):
                loc = part.location
                if part.rawText and manager.isMacroLoc(loc):
                    macros.append([cursor, part.kind.name, part.rawText,
                                   physical(manager.getFullyOriginalLoc(loc)),
                                   physical(manager.getFullyExpandedLoc(loc))])
                cursor += 1
            else:
                require(part not in index, "shared syntax node")
                index[part] = len(index)

        for tree in trees:
            tree.root.visit(inspect)

    def bind(node):
        syntax = getattr(node, "syntax", None)
        if syntax is None:
            return [-2, None, None]
        if syntax not in index:
            return [-1, None, None]
        parent = syntax.parent
        while parent is not None and not parent.kind.name.endswith("Declaration"):
            parent = parent.parent
        enclosing = None
        if parent is not None:
            enclosing = index[parent]
            key = str(enclosing)
            if key not in declarations:
                words = []

                def add(t):
                    if isinstance(t, parsing.Token):
                        require(not t.isMissing and len(words) < 1_000_000, "declaration text")
                        words.append(t.rawText)

                parent.visit(add)
                declarations[key] = [parent.kind.name, words]
        return [index[syntax], syntax.kind.name, enclosing]

    def observe(o, s, family, node):
        record = ref["instances"][o]
        group = owners.setdefault(o, [record["module"], [], []])
        require(len(group[1]) == s and record["sites"][s][0] == family, "site identity")
        if family == "assignment" and node.isCompound:
            def remember(child):
                if isinstance(child, ast.BinaryExpression) and child.syntax is None:
                    compounds[o, child] = s
            node.visit(remember)
        link = bind(node)
        fact = None
        if link[0] == -2:
            if family == "instance":
                fact = dict(identity=[family, o, record["module"]])
            elif family == "binary_operator":
                fact = dict(identity=[family, node.op.name], compound_assignment=compounds[o, node])
            elif family == "variable":
                fact = dict(identity=[family, node.name, int(node.flags)])
            elif family == "call":
                fact = dict(identity=[family, node.subroutineName, len(node.arguments)])
        group[1].append([*record["sites"][s], *link, fact])

    def other(o, node, role):
        kind, link = node.kind.name, bind(node)
        fact = None
        if link[0] == -2 and kind == "NamedValue":
            sym = node.symbol
            fact = ["name", sym.kind.name, sym.name, sym.hierarchicalPath]
        owners[o][2].append([kind, role, *link, fact])

    actual = census(design, root, observe_trees=register, observe=observe, observe_other=other)
    require(actual == ref, "reference population")
    return dict(owners=owners, declarations=declarations, macros=macros)


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    raw = (folder/"562.json").read_bytes()
    require(sha256(raw).hexdigest() == H21[stem][1], "snapshot drift")
    design, ref, _, _ = panel(reports, root, stem)
    blocks = witness(design, root, ref, json.loads(raw))
    require(digest(blocks) == COMB[stem], "changed H23 paths")
    return dict(blocks=blocks, context=context(design, root, ref))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), {k: len(v) for k, v in result["context"].items()})
