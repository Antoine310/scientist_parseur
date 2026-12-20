"""Reversible LF source plus an optional physical always_comb write index.

No question, elaborated hierarchy, set of useful names or answer oracle is
available to the renderer. It accepts a bounded subset, not arbitrary SV.
"""
from collections import defaultdict

from .comb_snapshot import extract
from .completeness_reference import digest
from .native_ledger import require
from .raw_anchors import lex
from .snapshot_conservation import compare_bytes


FORMAT = "RTL numéroté, une ligne par numéro.\n"
GUIDE = ("Index syntaxique des always_comb, hors élaboration et exécution. "
         "@bloc cible | opérateur et position ligne.colonne, puis /contrôles extérieurs vers intérieurs. "
         "T/F = then/else, C0… = branche case dès zéro, B = corps de boucle.\n")


def regions(raw: bytes):
    """Match physical keyword pairs using the lexer, never strings or comments."""
    stream, errors = lex(raw)
    require(not errors, "physical lexer diagnostics")
    items = list(stream.items())
    cursor = 0
    while cursor < len(items):
        at, (offset, kind, _) = items[cursor]
        cursor += 1
        if kind != "AlwaysCombKeyword":
            continue
        require(cursor < len(items) and items[cursor][1][-1] == "begin", "expected begin")
        depth, first = 0, cursor-1
        while cursor < len(items):
            _, (stop, _, word) = items[cursor]
            cursor += 1
            require(word != "always_comb", "nested process")
            depth += int(word == "begin")-int(word == "end")
            if depth == 0:
                segment = raw[offset:stop+len(word)]
                require(b"`" not in segment and len(segment) <= 1024**2, "macro or block limit")
                yield at, segment, [[*point, token] for point, (_, _, token) in items[first:cursor]]
                break
        else:
            raise ValueError("unclosed always_comb")


def physical(raw: bytes) -> tuple[dict, list]:
    """Apply the H23 downward walk to each physical block in file order."""
    from pyslang import SourceManager, syntax

    blocks, differences = {}, []
    starts = [0]+[i+1 for i, b in enumerate(raw) if b == 10]

    def stream(tokens):
        return [(starts[y-1]+x-1, word) for y, x, word in tokens]

    for (line, col), segment, expected in regions(raw):
        manager = SourceManager()
        code = "module context_file;\n"+" "*(col-1)+segment.decode()+"\nendmodule"
        tree = syntax.SyntaxTree.fromText(code, manager)
        require(not len(tree.diagnostics), "isolated block syntax")

        def locate(location):
            return [0, manager.getLineNumber(location)+line-2, manager.getColumnNumber(location)]

        candidates = []
        tree.root.visit(lambda n: candidates.append(n) if n.kind.name == "AlwaysCombBlock" else None)
        require(len(candidates) == 1 and line not in blocks, "ambiguous process")
        block = extract(candidates[0], locate)
        tokens = block["tokens"]
        require(not block["actions"] and block["writes"], "unverified process")
        if tokens != expected:
            details = compare_bytes(raw, stream(expected), stream(tokens))
            differences.append(dict(line=line, **details))

        def words(span):
            return [t[2] for t in tokens[span[0]:span[1]]]

        frames = []
        for f in block["frames"]:
            head = f["header"]
            frames.append((tokens[head[0]][:2], digest([words(head), list(map(words, f["labels"]))])))
        rows = []
        for write in block["writes"].values():
            i = write["operator"]
            path = [[frames[j][0], role, frames[j][1]] for j, role in write["path"]]
            rows.append([tokens[i][:2], words((write["start"], i)), tokens[i][2],
                         words((i+1, write["stop"])), path])
        blocks[line] = sorted(rows)
    return blocks, differences


def _position(at: list) -> str:
    return f"{at[0]}.{at[1]}"


def _role(role: str) -> str:
    if role.startswith("label") and role[5:].isdecimal():
        return "C"+role[5:]
    require(role in ("then", "else", "body"), "unencoded loop phase")
    return {"then": "T", "else": "F", "body": "B"}[role]


def index(blocks: dict) -> str:
    records = []
    for line, rows in blocks.items():
        targets = defaultdict(list)
        for pos, lhs, operator, _, path in rows:
            require(lhs and all(word.split() == [word] and "|" not in word for word in lhs),
                    "unrepresentable target")
            trail = "".join("/"+_position(at)+_role(role) for at, role, _ in path)
            targets[" ".join(lhs)].append(operator+_position(pos)+trail)
        for target, sites in targets.items():
            records.append(f"@{line} {target} | {' '.join(sites)}\n")
    return "".join(records)


def contexts(files: dict[str, tuple[str, bytes]]) -> tuple[dict, dict, dict]:
    """N and I share identical source records. Preserve all file bytes, including spaces."""
    require(0 < len(files) <= 32 and ("" not in files or len(files) == 1), "file scope")
    parts = {"N": [FORMAT], "I": [FORMAT, GUIDE]}
    evidence, differences = {}, {}
    for tag, (name, raw) in files.items():
        require((not tag or len(tag) == 1 and "A" <= tag <= "Z") and name and name not in evidence
                and not any(ch.isspace() for ch in name), "file identity")
        require(0 < len(raw) <= 16*1024**2 and raw.endswith(b"\n")
                and not any(b in raw for b in (b"\r", b"\x00")), "expected LF source")
        evidence[name], changed = physical(raw)
        if changed:
            differences[name] = changed
        header = f"[{tag} {name}]\n" if tag else ""
        full = header+"".join(f"{n} {row}\n" for n, row in enumerate(raw.decode()[:-1].split("\n"), 1))
        parts["N"].append(full)
        parts["I"].extend((full, index(evidence[name])))
    return {k: "".join(v).encode() for k, v in parts.items()}, evidence, differences
