"""Independent, upward lexical witness on both frozen populations of always_comb."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.native_register_bodies import syntax_words
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h22_inputs import read


def prefix(syntax, last) -> list:
    from pyslang.parsing import Token
    tokens = []
    done = False

    def add(t):
        nonlocal done
        if not done and isinstance(t, Token):
            require(not t.isMissing and len(tokens) < 65536, "bad header token")
            tokens.append(t.rawText)
            done = t.location == last.location

    syntax.visit(add)
    require(done, "header end")
    return tokens


def frame(syntax) -> str:
    labels = []
    end = syntax.closeParen
    if syntax.kind.name == "CaseStatement":
        if syntax.matchesOrInside.rawText:
            end = syntax.matchesOrInside
        for item in syntax.items:
            labels.append(prefix(item, item.colon if item.colon.rawText else item.defaultKeyword))
    return digest([prefix(syntax, end), labels])


def ascend(child, locate, cache: dict) -> tuple:
    path = []
    for _ in range(256):
        parent = child.parent
        require(parent is not None, "no enclosing process")
        kind = parent.kind.name
        if kind == "AlwaysCombBlock":
            return locate(parent.keyword.location), list(reversed(path))
        if kind == "ForLoopStatement":
            if child in parent.initializers:
                role = "init"
            elif child in parent.steps:
                role = "step"
            else:
                require(child == parent.statement, "unclassified loop phase")
                role = "body"
        elif kind == "ConditionalStatement":
            require(child == parent.statement or child == parent.elseClause, "non-arm conditional")
            role = "else" if child.kind.name == "ElseClause" else "then"
        elif kind == "CaseStatement":
            role = "label" + str(list(parent.items).index(child))
        elif kind in {"ExpressionStatement", "ElseClause", "SequentialBlockStatement",
                    "StandardCaseItem", "DefaultCaseItem"}:
            child = parent
            continue
        else:
            raise ValueError(f"unclassified syntax parent {kind}")
        if parent not in cache:
            cache[parent] = frame(parent)
        path.append([locate(parent.getFirstToken().location), role, cache[parent]])
        child = parent
    raise ValueError("excessive ancestry")


def witness(design, root: Path, ref: dict, snapshot: dict) -> dict:
    from pyslang import ast
    owners, paths, actions, cache = {}, {}, [], {}
    for proc in snapshot["processes"]:
        if proc["kind"] == "AlwaysComb":
            for slot in proc["writes"]:
                key = proc["instance"], slot
                require(key not in owners, "ambiguous parent")
                owners[key] = (proc["slot"], proc["at"])

    def visit(o, s, family, node, locate):
        if family == "process" and node.procedureKind.name == "AlwaysComb":
            def inspect(child):
                if not isinstance(child, ast.Statement):
                    return
                kind = child.kind.name
                if kind not in ("Break", "Continue", "ImmediateAssertion"):
                    return
                sy = child.syntax
                at, steps = ascend(sy, locate, cache)
                require(at == locate(node.syntax.keyword.location), "detached action")
                actions.append([o, s, kind, locate(sy.getFirstToken().location), syntax_words(sy), steps])
            node.body.visit(inspect)
        if family == "assignment" and (o, s) in owners:
            sy = node.syntax
            at, steps = ascend(sy, locate, cache)
            proc, origin = owners[o, s]
            require(at == origin, "wrong assignment parent")
            paths[o, s] = [o, s, proc, locate(sy.operatorToken.location),
                           syntax_words(sy.left), sy.operatorToken.rawText, syntax_words(sy.right), steps]

    require(census(design, root, observe_location=visit) == ref, "wrong elaboration")
    require(paths.keys() == owners.keys(), "missing assignment")
    return dict(rows=[paths[key] for key in sorted(paths)], actions=sorted(actions, key=encode))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    root = Path(root).resolve()
    _, _, snap, _ = read(Path(reports), stem, Path(folder))
    design, ref, _, _ = panel(Path(reports), root, stem)
    data = witness(design, root, ref, snap)
    with Path(target).open("xb") as f:
        f.write(encode(data))
    print(stem, digest(data), len(data["rows"]), Counter(r[2] for r in data["actions"]),
          Counter(r[5] for r in data["rows"]))
