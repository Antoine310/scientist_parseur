"""Reversible notation for ports, declarations and common process heads."""
from __future__ import annotations

from collections import Counter
import re

from ._effects_sv import IDENT, Word, require


def port_keys(lines, words, ports):
    """Define abbreviations once alongside port directions and shapes."""
    taken = {w.text for w in words} | {p["name"] for p in ports} | {"IN", "OUT", "LET", "CFG"}
    counts = Counter(w.text for w in words)
    by_name = {}
    for port in ports:
        name = port["name"]
        if port["direction"] not in ("In", "Out") or not counts[name]:
            continue
        if counts[name] < 2 or name.count("_") * counts[name] < 3 or len(name) < 5:
            continue
        parts = re.findall(r"[a-zA-Z0-9]+", name)
        if not parts:
            continue
        initials = "".join(p[0] for p in parts)
        root = max(parts, key=len)
        options = [root[0], root[:2], initials, parts[0][0]+parts[-1][:2], root[:3]]
        key = next((x.upper() for x in options if IDENT.fullmatch(x) and x.upper() not in taken), None)
        if key:
            taken.add(key)
            by_name[name] = key
    for i, line in enumerate(lines):
        if line.startswith(("IN ", "OUT ")):
            lines[i] = re.sub(r"(?<= )([a-zA-Z_][\w$]*)", lambda m: (
                by_name[m[0]] + "=" + m[0] if m[0] in by_name else m[0]), line)
    return {v:k for k,v in by_name.items()}, [
        Word(by_name.get(w.text, w.text), w.kind, w.pos) if w.kind == "Identifier" else w for w in words]


def read_keys(line, aliases):
    if line.startswith(("IN ", "OUT ")):
        for key, name in re.findall(r" ([A-Z][A-Z0-9]*)=([A-Za-z_][\w$]*)", line):
            require(key not in aliases, "port alias conflict")
            aliases[key] = name


DECL = re.compile(r"(reg|logic|wire)(?:\[(\d{1,6}):0\])? ([\w,'=]+);")
EVENT = re.compile(r"^(always(?:_ff)?) @\(((?:(?:pos|neg)edge \w+)(?: or (?:pos|neg)edge \w+)*)\)")


def compact(text: str) -> str:
    out, block = [], []
    kind, indent = "", ""

    def flush():
        if block:
            out.append(indent + kind + " " + " ".join(block))
            block.clear()

    for line in text.splitlines():
        row = line.lstrip()
        pad = line[:len(line) - len(row)]
        m = DECL.fullmatch(row)
        if m and all(re.fullmatch(r"[a-zA-Z_]\w*(?:='[01])?", d) for d in m[3].split(",")):
            if (pad, m[1]) != (indent, kind):
                flush()
            kind, indent = m[1], pad
            width = "[" + str(int(m[2])+1) + "]" if m[2] else ""
            block.append(width + m[3].replace("='0", "=0").replace("='1", "=all1"))
            continue
        flush()
        if '"' not in row:
            def timing(m):
                events = m[2].replace("posedge ", "+").replace("negedge ", "-").replace(" or ", ",")
                return ("ff" if m[1] == "always_ff" else "") + "@" + events
            row = EVENT.sub(timing, row)
            row = re.sub(r"^always @\( \* \)", "@(*)", row)
            row = re.sub(r"^always @\*", "@*", row)
            row = re.sub(r"^always_comb\b", "comb", row)
            if row.startswith("assign "):
                row = "→" + row[7:]
        out.append(pad + row)
    flush()
    return "\n".join(out)


def expand(row: str) -> str:
    m = re.fullmatch(r"(reg|logic|wire) ([\w,= \[\]]+)", row)
    if m:
        result = []
        for field in m[2].split():
            part = re.fullmatch(r"(?:\[([1-9]\d{0,6})\])?([a-zA-Z_][\w,=]*)", field)
            require(part, "invalid field")
            size = f"[{int(part[1])-1}:0]" if part[1] else ""
            declarators = part[2].replace("=0", "='0").replace("=all1", "='1")
            result.append(f"{m[1]}{size} {declarators};")
        return " ".join(result)
    if row.startswith("out "):
        return re.sub(r"^out (\w+)(?:\[\d+\])?=", r"assign \1=", row)
    if row.startswith("→"):
        return "assign " + row[1:]
    if row.startswith(("@*", "@(*)")):
        return "always " + row
    if row.startswith("comb:") or row.startswith("comb "):
        return "always_comb" + row[4:]

    def event(m):
        names = [("posedge " if x[0] == "+" else "negedge ") + x[1:] for x in m[2].split(",")]
        return ("always_ff" if m[1] else "always") + " @(" + " or ".join(names) + ")"
    return re.sub(r"^(ff)?@([+-]\w+(?:,[+-]\w+)*)", event, row)


def outputs(lines, rendered, ports, keys):
    """Show direct whole-port drivers once, at their source position."""
    single = {p["name"]: p["shape"] for p in ports if p["direction"] == "Out"
              and re.fullmatch(r"(?:\[\d+\])?", p["shape"]) and p["name"] not in keys.values()}
    names = re.findall(r"^ *→([a-zA-Z_]\w*)=", rendered, re.M)
    direct = {n for n, count in Counter(names).items() if n in single and count == 1}
    for i, line in enumerate(lines):
        if line.startswith("OUT "):
            lines[i] = re.sub(r" ([a-zA-Z_]\w*)(?:\[\d+\])?(?= |$)", lambda m:
                              "" if m[1] in direct else m[0], line)
    return re.sub(r"^( *)→([a-zA-Z_]\w*)=", lambda m:
                  f"{m[1]}out {m[2]}{single[m[2]]}=" if m[2] in direct else m[0], rendered, flags=re.M)


def squeeze(text):
    """Inline a one-row anonymous block without dropping the scope."""
    rows = text.splitlines()
    out, i = [], 0
    while i < len(rows):
        line = rows[i]
        n = len(line) - len(line.lstrip())
        if (line.endswith("):") or line.strip() == "else:") and i+1 < len(rows):
            next_line = rows[i+1].strip()
            if (len(next_line) <= 72 and next_line.endswith(";") and '"' not in next_line
                    and (i+2 == len(rows) or len(rows[i+2])-len(rows[i+2].lstrip()) <= n)):
                line += " " + next_line
                i += 1
        out.append(line)
        i += 1
    return "\n".join(out)


def unsqueeze(text):
    for line in text.splitlines():
        if '"' not in line and line.endswith(";"):
            match = re.fullmatch(r"( *)(.*?\):|else:) (.+)", line)
            if match:
                yield match[1] + match[2]
                yield match[1] + "  " + match[3]
                continue
        yield line


def inline_inputs(lines, text, ports, words):
    """Single-use inputs can be declared next to the read with their effective width."""
    counts = Counter(w.text for w in words)
    inputs = {p["name"]: p["shape"] for p in ports if p["direction"] == "In"
              and counts[p["name"]] == 1 and p["name"].count("_") >= 2
              and re.fullmatch(r"(?:\[\d+\])?", p["shape"])}
    if not inputs or '"' in text:
        return text
    # Never rewrite an identifier inside an alias, path, number or event.
    done = set()

    def field(m):
        key = m[0]
        if key not in inputs:
            return key
        done.add(key)
        return "in" + inputs[key] + "." + key

    text = re.sub(r"(?<![\w$.'@])\b[A-Za-z_][\w$]*\b", field, text)
    for i, line in enumerate(lines):
        if line.startswith("IN "):
            lines[i] = re.sub(r" ([a-zA-Z_]\w*)(?:\[\d+\])?(?= |$)", lambda m:
                              "" if m[1] in done else m[0], line)
    return text


def port_declarations(lines, text, ports, keys):
    """Non-ANSI module ports already have their widths and directions in the header."""
    lookup = {p["name"]:p for p in ports}
    block = []
    original = []
    for line in text.splitlines():
        m = re.fullmatch(r"(input|output) (wire|reg)(?:\[\d+:0\])? (\w+);", line)
        if m:
            p = lookup.get(keys.get(m[3], m[3]))
            if not p or not re.fullmatch(r"(?:\[\d+\])?", p["shape"]):
                return text
            original.append(line)
            block.append(m[3] if m[2] == "wire" else "reg:" + m[3])
    if len(block) < 3 or len(block) != len(ports):
        return text
    return text.replace("\n".join(original), "ports " + " ".join(block))


def restore_ports(row, header):
    declarations = {}
    for line in header.splitlines():
        if line.startswith(("IN ", "OUT ")):
            direction = "input" if line.startswith("IN ") else "output"
            for name in line.split()[1:]:
                m = re.fullmatch(r"(\w+)(?:=\w+)?(?:\[(\d+)\])?", name)
                require(m, "bad non-ANSI header")
                declarations[m[1]] = direction, (f"[{int(m[2])-1}:0]" if m[2] else "")
    out = []
    for item in row.split()[1:]:
        reg = item.startswith("reg:")
        name = item.removeprefix("reg:")
        direction, dim = declarations[name]
        out.append(f"{direction} {'reg' if reg else 'wire'}{dim} {name};")
    return " ".join(out)


def output_groups(text):
    """Factor a shared prefix only across complete adjacent port definitions."""
    import os
    result, current = [], []
    pattern = re.compile(r"( *)out (\w+)(.*;)")

    def flush():
        if not current:
            return
        prefix = os.path.commonprefix([m[2] for m in current])
        prefix = prefix[:prefix.rfind("_")+1]
        if len(current) >= 3 and len(prefix) >= 2 and all(len(m[2]) > len(prefix) for m in current):
            result.append(current[0][1] + "out " + prefix + "{")
            result.extend(m[1] + "  " + m[2][len(prefix):] + m[3] for m in current)
            result.append(current[0][1] + "}")
        else:
            result.extend(m[0] for m in current)
        current.clear()

    for line in text.splitlines():
        m = pattern.fullmatch(line)
        if not m or (current and (m[1] != current[0][1] or
                                  m[2].split("_")[0] != current[0][2].split("_")[0])):
            flush()
        if m:
            current.append(m)
        else:
            result.append(line)
    flush()
    return "\n".join(result)


def ungroup(text):
    prefix, result = "", []
    for line in text.splitlines():
        m = re.fullmatch(r"( *)out (\w+_)\{", line)
        if m:
            indent, prefix = m.groups()
        elif prefix and line == indent + "}":
            prefix = ""
        elif prefix:
            result.append(indent + "out " + prefix + line.strip())
        else:
            result.append(line)
    require(not prefix, "unterminated port group")
    return "\n".join(result)
