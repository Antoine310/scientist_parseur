"""Resolve visible packed configuration and present single asynchronous clears."""
from __future__ import annotations

from collections import Counter
import re

from pyslang import ast

from ._effects_sv import Word, join


def external(inst, words, values, unresolved):
    """An oversized packed parameter can be fully covered by its scalar fields."""
    known = set()
    for p in inst.body.parameters:
        if (p.name in unresolved and isinstance(p, ast.ParameterSymbol)
                and isinstance(p.type.canonicalType, ast.PackedStructType)):
            for field in p.type.canonicalType:
                if isinstance(field, ast.FieldSymbol):
                    t = field.type.canonicalType
                    if t.isIntegral and (t.isScalar or t.isSimpleBitVector):
                        known.add(p.name + "." + field.name)
    needed = set()
    for i, word in enumerate(words):
        if word.text not in unresolved:
            continue
        path = join(words[i:i+3])
        if (path not in known or path not in values or
                i and words[i-1].text in ("::", ".") or
                i+3 < len(words) and words[i+3].text in ("[", ".")):
            needed.add(word.text)
    return [p for p in unresolved if p in needed]


def configuration(lines, words, values, reserved):
    """Share repeated field names between CFG and the body with explicit LETs."""
    paths = {k for k in values if "." in k}
    if not paths:
        return {}, words
    sites = {}
    for i in range(len(words)-2):
        if words[i+1].text == "." and (not i or words[i-1].text not in (".", "::")):
            path = join(words[i:i+3])
            if path in paths:
                sites[i] = path
    counts = Counter(sites.values())
    taken = reserved | {w.text for w in words} | {"IN", "OUT", "LET", "CFG"}
    short = {}
    for path, count in counts.items():
        if count < 2 or len(path) < 10:
            continue
        field = path.split(".")[-1]
        initial = "".join(s[0] for s in re.findall("[a-zA-Z]+", field)).upper()
        for candidate in (initial[:1], initial[:2], field[:2].upper()):
            if candidate.isalpha() and candidate not in taken:
                short[path] = candidate
                taken.add(candidate)
                break
    if not short:
        return {}, words
    for i, line in enumerate(lines):
        if line.startswith("CFG "):
            lines[i] = re.sub(r"(?<= )[\w$]+\.[\w$]+(?==)", lambda m: short.get(m[0], m[0]), line)
    result, i = [], 0
    while i < len(words):
        name = short.get(sites.get(i))
        if name:
            result.append(Word(name, "Identifier", words[i].pos))
            i += 3
        else:
            result.append(words[i])
            i += 1
    return {v:k for k,v in short.items()}, result


CLOCK = re.compile(r"( *)(ff)?@([+-]\w+),([+-]\w+):")
CLEAR = re.compile(r"if\(([!~])(\w+)\): (.+;)")
ASYNCHRONOUS = re.compile(r"( *)(ff)?@(async\([!~]\w+\)|\+\w+),(async\([!~]\w+\)|\+\w+): (.+;)")
DRIVE = re.compile(r"( *)(logic|wire) ([\w,\[\]= ]*?)(\b[a-zA-Z_]\w*)←([^;]+);")


def compact(text, ports, keys, log):
    """Keep initial values, assignment kinds, priority and event order explicit."""
    if '"' in text:
        return text
    scalar = {p["name"] for p in ports if p["direction"] == "In" and p["bits"] == 1
              and p["shape"] == ""}
    lines = text.splitlines()
    result, i = [], 0
    while i < len(lines):
        head = CLOCK.fullmatch(lines[i])
        if head and i+2 < len(lines):
            pad, ff, a, b = head.groups()
            arm = lines[i+1].removeprefix(pad+"  ")
            guard = CLEAR.fullmatch(arm)
            if (guard and lines[i+1].startswith(pad+"  ") and
                    lines[i+2].startswith(pad+"  else:") and
                    all(keys.get(e[1:], e[1:]) in scalar for e in (a, b))
                    and a[0] != b[0] and "-"+guard[2] in (a,b)
                    and re.fullmatch(r"(?:(?:\w+,)*\w+<=(?:0|'0|1|'1|'\{default:0\});)+", guard[3])):
                reset = f"async({guard[1]}{guard[2]})"
                event = ",".join(reset if e.startswith("-") else e for e in (a,b))
                result.append(f"{pad}{ff or ''}@{event}: {guard[3]}")
                log.append(dict(reason="asynchronous reset", event=[a,b], guard=guard[1]+guard[2]))
                i += 2
                continue
        if lines[i].lstrip().startswith(("logic ", "wire ")) and i+1 < len(lines):
            drive = re.fullmatch(r"( *)assign (\w+)=([^;]+);", lines[i+1])
            if (drive and re.fullmatch(re.escape(drive[1])+r"(?:logic|wire) [\w,\[\]= ]*"
                                       +r"\b"+re.escape(drive[2]), lines[i])):
                result.append(lines[i]+"←"+drive[3]+";")
                log.append(dict(reason="continuous driver at declaration", signal=drive[2]))
                i += 2
                continue
        result.append(lines[i])
        i += 1
    return "\n".join(result)


def restore(text: str) -> str:
    if '"' in text:
        return text
    lines = []
    for line in text.splitlines():
        head = ASYNCHRONOUS.fullmatch(line)
        drive = DRIVE.fullmatch(line)
        if head and (head[3].startswith("+") != head[4].startswith("+")):
            pad, ff, a, b, clear = head.groups()
            cond = (b if a.startswith("+") else a)[6:-1]
            event = ",".join(e if e.startswith("+") else "-"+cond[1:] for e in (a,b))
            lines.extend([f"{pad}{ff or ''}@{event}:", f"{pad}  if({cond}): {clear}"])
        elif drive:
            lines.extend([line.split("←", 1)[0], f"{drive[1]}assign {drive[4]}={drive[5]};"])
        else:
            lines.append(line)
    return "\n".join(lines)
