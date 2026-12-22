"""Decode H29 text without RTL, slang, a tokenizer or the renderer."""
import re

# These independent strings form part of the presentation contract.
NUMBERED = "RTL numéroté, une ligne par numéro."
LEGEND = ("Index syntaxique des always_comb, hors élaboration et exécution. "
          "@bloc cible | opérateur et position ligne.colonne, puis /contrôles extérieurs vers intérieurs. "
          "T/F = then/else, C0… = branche case dès zéro, B = corps de boucle.")
POINT = r"([1-9][0-9]*)\.([1-9][0-9]*)"


def check(ok):
    if not ok:
        raise ValueError("invalid file context")


def entry(text: str, rows: list) -> tuple:
    """Return one operator coordinate and all its lexical enclosing arms."""
    address, *branches = text.split("/")
    match = re.fullmatch(r"([+*/%&|^<>-]*=)"+POINT, address)
    check(match)
    op, n, c = match.groups()
    pos = (int(n), int(c))
    check(pos[0] <= len(rows) and rows[pos[0]-1].encode()[pos[1]-1:].startswith(op.encode()))
    path = []
    for part in branches:
        m = re.fullmatch(POINT+r"(T|F|B|C0|C[1-9][0-9]*)", part)
        check(m)
        line, column, code = m.groups()
        role = {"T": "then", "F": "else", "B": "body"}.get(code, "label"+code[1:])
        loc = (int(line), int(column))
        check((not path or path[-1][0] < loc) and loc < pos)
        path.append((loc, role))
    return pos, op, tuple(path)


def recover(body: bytes, *, indexed: bool) -> list:
    """The unnamed local source is identified by the caller's common prompt."""
    check(type(body) is bytes and body.endswith(b"\n") and b"\r" not in body and b"\x00" not in body)
    records = body[:-1].decode().split("\n")
    check(records[0] == NUMBERED and (not indexed or records[1:2] == [LEGEND]))
    i = 1+int(indexed)
    seen, files = set(), []
    while i < len(records):
        tag = name = ""
        if records[i].startswith("["):
            header = re.fullmatch(r"\[([A-Z]) (\S+)\]", records[i])
            check(header)
            tag, name = header.groups()
            i += 1
        check(tag not in seen and (not seen or (tag and "" not in seen)))
        seen.add(tag)
        rows = []
        while i < len(records) and records[i][:1].isdigit():
            number, sep, line = records[i].partition(" ")
            check(sep and number == str(len(rows)+1))
            rows.append(line)
            i += 1
        check(rows)
        targets, used = {}, set()
        last = 0
        while i < len(records) and records[i].startswith("@"):
            m = re.fullmatch(r"@([1-9][0-9]*) ([^|]+) \| (.+)", records[i])
            check(indexed and m)
            block, target, refs = m.groups()
            b = int(block)
            check(last <= b <= len(rows) and "always_comb" in rows[b-1])
            key = b, target
            check(key not in targets)
            values = [entry(site, rows) for site in refs.split(" ")]
            check(values == sorted(values))
            for pos, _, _ in values:
                check(pos not in used and b <= pos[0])
                used.add(pos)
            targets[key] = values
            last = b
            i += 1
        files.append((tag, name, ("\n".join(rows)+"\n").encode(), targets))
    check(files)
    return files
