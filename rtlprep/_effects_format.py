"""Reversible notation for ports, declarations and common process heads."""
from __future__ import annotations

from collections import Counter
import re

from ._effects_sv import Word, require
from ._effects_state import labels


def port_keys(lines, words, ports, groups=False):
    """Define abbreviations once alongside port directions and shapes."""
    taken = {w.text for w in words} | {p["name"] for p in ports} | {"IN", "OUT", "LET", "CFG"}
    counts = Counter(w.text for w in words)
    # Aliases are decoded as identifiers, never as SystemVerilog keywords.
    taken.update(("if", "do", "or", "in"))
    families = Counter(p["name"].rpartition("_")[0] for p in ports
                       if p["direction"] == "In" and counts[p["name"]] and p["name"].count("_") >= 2)
    selected = []
    for p in ports:
        name = p["name"]
        family = groups and p["direction"] == "In" and families[name.rpartition("_")[0]] >= 5
        if p["direction"] in ("In", "Out") and counts[name] and (
                family or (len(name) >= 5 and counts[name] >= 2 and counts[name]*name.count("_") >= 3)):
            selected.append(name)
    by_name = labels(selected, taken, lower=True)
    for i, line in enumerate(lines):
        if line.startswith(("IN ", "OUT ")):
            lines[i] = re.sub(r"(?<= )([a-zA-Z_][\w$]*)", lambda m: (
                by_name[m[0]] + "=" + m[0] if m[0] in by_name else m[0]), line)
    return {v:k for k,v in by_name.items()}, [
        Word(by_name.get(w.text, w.text), w.kind, w.pos) if w.kind == "Identifier" else w for w in words]


def read_keys(line, aliases):
    if line.startswith(("IN ", "OUT ")):
        for key, name in re.findall(r" ([a-zA-Z][a-zA-Z0-9]*)=([A-Za-z_][\w$]*)", line):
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


def outputs(lines, rendered, ports, keys, inline=False):
    """Show direct whole-port drivers once, at their source position."""
    single = {p["name"]: p["shape"] for p in ports if p["direction"] == "Out"
              and re.fullmatch(r"(?:\[\d+\])?", p["shape"]) and p["name"] not in keys.values()}
    if inline:
        for key, name in keys.items():
            p = next(p for p in ports if p["name"] == name)
            if p["direction"] == "Out" and re.fullmatch(r"(?:\[\d+\])?", p["shape"]):
                single[key] = p["shape"] + "(" + key + ")"
    names = re.findall(r"^ *→([a-zA-Z_]\w*)=", rendered, re.M)
    direct = {n for n, count in Counter(names).items() if n in single and count == 1}
    for i, line in enumerate(lines):
        if line.startswith("OUT "):
            lines[i] = re.sub(r" ([a-zA-Z_]\w*)(?:=\w+)?(?:\[\d+\])?(?= |$)", lambda m:
                              "" if m[1] in direct else m[0], line)
    return re.sub(r"^( *)→([a-zA-Z_]\w*)=", lambda m:
                  f"{m[1]}out {keys.get(m[2], m[2])}{single[m[2]]}=" if m[2] in direct else m[0], rendered, flags=re.M)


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
            fields = [m[2][len(prefix):] + m[3] for m in current]
            head = current[0][1] + "out " + prefix + "{"
            simple = all(re.fullmatch(r"\w+(?:\[\d+\])?(?:\(\w+\))?=(?:[\w']+|\{\d+\{\w+\}\});", f)
                         for f in fields)
            if ((simple or sum(map(len, fields)) <= 100) and sum(map(len, fields)) + len(head) <= 144
                    and all(f.count(";") == 1 and '"' not in f for f in fields)):
                result.append(head + "".join(fields) + "}")
            else:
                result.append(head)
                result.extend(current[0][1] + "  " + f for f in fields)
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
        single = re.fullmatch(r"( *)out (\w+_)\{(.+;)\}", line)
        if single:
            result.extend(single[1] + "out " + single[2] + x + ";" for x in single[3][:-1].split(";"))
            continue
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


def interfaces(header: list[str]) -> list[str]:
    """Expose the common prefix of consecutive ports once. Fields keep their shapes."""
    import os
    result = []
    for line in header:
        if not line.startswith(("IN ", "OUT ")):
            result.append(line)
            continue
        items = line.split()
        out, i = [items[0]], 1
        while i < len(items):
            group = []
            for item in items[i:]:
                m = re.fullmatch(r"(\w+=)?(\w+)(\[\d+\])?", item)
                if not m or "_" not in m[2] or (group and not m[2].startswith(group[0][2].split("_")[0]+"_")):
                    break
                group.append(m)
            prefix = os.path.commonprefix([m[2] for m in group])
            prefix = prefix[:prefix.rfind("_")+1]
            if (len(group) >= 3 and len(prefix) >= 2 and
                    all(len(m[2]) > len(prefix) for m in group)):
                fields = [(m[1] or "") + m[2][len(prefix):] + (m[3] or "") for m in group]
                out.append(prefix + "{" + " ".join(fields) + "}")
                i += len(group)
            else:
                out.append(items[i])
                i += 1
        result.append(" ".join(out))
    return result


def expand_interfaces(header: str) -> str:
    def unprefix(m):
        names = []
        for field in m[2].split():
            key, eq, tail = field.partition("=")
            names.append((key + eq if eq else "") + m[1] + (tail if eq else key))
        return " ".join(names)
    pattern = r"(?<= )(\w+_)\{([\w=\[\]]+(?: [\w=\[\]]+){2,})\}"
    return "\n".join(re.sub(pattern, unprefix, line) if line.startswith(("IN ", "OUT "))
                     else line for line in header.splitlines())


def parallel_zeros(text: str) -> str:
    """Ordered scalar writes, keeping their operator and fill literal distinct."""
    def group(m):
        names = [i.split(m[2])[0] for i in m[0].split(";")[:-1]]
        return ",".join(names) + m[2] + m[3] + ";"
    return re.sub(r"(?<!\S)([a-zA-Z_]\w*)(<=|=)('0|0);(?:[a-zA-Z_]\w*\2\3;){1,}", group, text)


def restore_zeros(text: str) -> str:
    def unpack(m):
        return "".join(key + m[2] + m[3] + ";" for key in m[1].split(","))
    return re.sub(r"(?<!\S)((?:[a-zA-Z_]\w*,)+[a-zA-Z_]\w*)(<=|=)('0|0);", unpack, text)


def initial_state(text: str) -> str:
    """Collect runs of static zero-initialized registers. X marks no initializer."""
    def form(m):
        fields = m[2].split(" ")
        if len(fields) < 3 or not all(re.fullmatch(
                r"(?:\[\d+\])?[A-Za-z_]\w*=0(?:,[A-Za-z_]\w*)*", f) for f in fields):
            return m[0]
        values = [f.replace("=0", "") for f in fields]
        values = [v.split(",")[0] + "".join("," + x + "=X" for x in v.split(",")[1:])
                  for v in values]
        result = m[1] + "reg(0) " + " ".join(values)
        return result if len(result) < len(m[0]) else m[0]
    return re.sub(r"^( *)reg (.+)$", form, text, flags=re.M)


def restore_initial_state(text: str) -> str:
    def restore(m):
        fields = []
        for field in m[2].split():
            first, comma, rest = field.partition(",")
            fields.append(first + "=0" + comma + rest.replace("=X", ""))
        return m[1] + "reg " + " ".join(fields)
    return re.sub(r"^( *)reg\(0\) (.+)$", restore, text, flags=re.M)

def output_aliases(text, aliases):
    """The port and its shorthand are visible at the site of the driver."""
    def declare(m):
        require(m[3] not in aliases, "port driver alias conflict")
        aliases[m[3]] = m[2]
        return m[1] + "out " + m[3] + "="
    return re.sub(r"^( *)out (\w+)(?:\[\d+\])?\(([a-zA-Z]\w*)\)=", declare, text, flags=re.M)


def column_copies(text: str) -> str:
    """Expose equal-arity whole-word transfers as corresponding column lists."""
    def group(m):
        if m[1].count(",") != m[2].count(","):
            return m[0]
        return m[1] + "<=" + m[2] + ";"
    fields = r"([a-zA-Z_]\w*(?:,[a-zA-Z_]\w*)+)"
    return re.sub(r"(?<![^\s;])\{" + fields + r"\}<=\{" + fields + r"\};", group, text)


def restore_columns(text: str) -> str:
    fields = r"([a-zA-Z_]\w*(?:,[a-zA-Z_]\w*)+)"
    return re.sub(r"(?<![^\s;])" + fields + "<=" + fields + ";", r"{\1}<={\2};", text)
