"""Reversible transition tables and bounded index searches in the SV2 view."""
from __future__ import annotations

import re

from ._effects_sv import require


ID = r"[A-Za-z_]\w*"
INIT = re.compile(r"( *)initial (" + ID + r")=([01]);")
CASE = re.compile(r"else case\((\{\w+(?:,\w+)+\})\) of")
LABEL = re.compile(r"(\d{1,3}'b[01]+|default):(.+)")
NEXT = re.compile(r"( *)@(\+\w+) (\w+)\(init=([01])\)<=if\((\w+)\) ([01]) else (.*)")
LIMIT = r"(?:\d+|[A-Za-z_]\w*(?:\.\w+)*)"


def tables(text: str, log: list) -> str:
    """Direct next-state rules only for identical initial and reset destinations."""
    lines = text.splitlines()
    result = []
    i = 0
    while i < len(lines):
        start = i
        m = INIT.fullmatch(lines[i])
        if m and i + 2 < len(lines):
            pad, dst, init = m.groups()
            head = re.fullmatch(re.escape(pad) + r"@(\+\w+) if\((\w+)\) " +
                                re.escape(dst) + r"<=([01]);", lines[i+1])
            tail = lines[i+2].removeprefix(pad)
            cond = re.fullmatch(r"else if\((\w+)\) " + re.escape(dst) + r"<=([^;]+);", tail)
            case = CASE.fullmatch(tail)
            if head and lines[i+2].startswith(pad) and (cond or case):
                clock, rst, val = head.groups()
                row = f"{pad}@{clock} {dst}(init={init})<=if({rst}) {val} else "
                if cond and (i+3 == len(lines) or not lines[i+3].strip().startswith("else")):
                    result.append(row + f"if({cond[1]}) {cond[2]};")
                    i += 3
                elif case:
                    arms = []
                    j = i+3
                    while j < len(lines) and lines[j].startswith(pad+"  "):
                        pair = LABEL.fullmatch(lines[j][len(pad)+2:])
                        if not pair:
                            break
                        label, effect = pair.groups()
                        if effect == " begin end":
                            value = "hold"
                        elif (effect.startswith(dst+"<=") and effect.endswith(";") and
                              effect.count(";") == 1 and effect[len(dst)+2:-1] != "hold"):
                            value = effect[len(dst)+2:-1]
                        else:
                            break
                        arms.append(f"{label}:{value};")
                        j += 1
                    if (len(arms) >= 2 and (j == len(lines) or not lines[j].startswith(pad+"  "))
                            and arms[-1].startswith("default:")):
                        result.append(row + "case" + case[1] + " " + "".join(arms))
                        i = j
                if i > start:
                    log.append(dict(reason="clocked transition", destination=dst, event=clock,
                                    initial=init, reset=rst, reset_value=val))
                    continue
        result.append(lines[i])
        i += 1
    return "\n".join(result)


def restore_tables(text: str) -> str:
    out = []
    for line in text.splitlines():
        m = NEXT.fullmatch(line)
        if not m:
            out.append(line)
            continue
        pad, clock, dst, init, reset, val, suffix = m.groups()
        out.extend([f"{pad}initial {dst}={init};", f"{pad}@{clock} if({reset}) {dst}<={val};"])
        if suffix.startswith("case{"):
            selector, _, fields = suffix[4:].partition(" ")
            require(fields.endswith(";"), "unterminated transition")
            out.append(f"{pad}else case({selector}) of")
            for item in fields[:-1].split(";"):
                pair = LABEL.fullmatch(item)
                require(pair, "invalid transition")
                action = " begin end" if pair[2] == "hold" else dst+"<="+pair[2]+";"
                out.append(pad+"  "+pair[1]+":"+action)
        else:
            cond, _, rhs = suffix.partition(" ")
            require(re.fullmatch(r"if\(\w+\)", cond) and rhs.endswith(";"), "invalid guard")
            out.append(pad + "else " + cond + " " + dst + "<=" + rhs)
    return "\n".join(out)


def searches(text: str, log: list) -> str:
    """Ascending last-hit reductions. A non-taken test leaves the previous hit intact."""
    head = re.compile(r"( *)for\(int unsigned (\w+)=0;\2<(" + LIMIT + r");\2\+\+\):")
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        m = head.fullmatch(lines[i])
        if m:
            pad, index, stop = m.groups()
            word = re.escape(index)
            hit = re.compile(r"if\((\w+)\[" + word + r"\]\): (\w+)=" + word + ";")
            j, entries = i+1, []
            while j < len(lines) and lines[j].startswith(pad+"  "):
                row = hit.fullmatch(lines[j][len(pad)+2:])
                if not row:
                    break
                entries.append(row.groups())
                j += 1
            targets = {dst for _, dst in entries}
            reads = {src for src, _ in entries} | {index, stop.split(".")[0]}
            if (entries and not (targets & reads) and len(targets) == len(entries)
                    and (j == len(lines) or not lines[j].startswith(pad+"  "))):
                out.append(f"{pad}last uint {index}=0..<{stop} " +
                           " ".join(f"{dst} if {src}[{index}]" for src,dst in entries))
                log.append(dict(reason="last matching index", counter=index, limit=stop, pairs=entries))
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def restore_searches(text: str) -> str:
    out = []
    for line in text.splitlines():
        m = re.fullmatch(r"( *)last uint (\w+)=0\.\.<(" + LIMIT + r") (.*)", line)
        if not m:
            out.append(line)
            continue
        pad, index, stop, fields = m.groups()
        out.append(f"{pad}for(int unsigned {index}=0;{index}<{stop};{index}++):")
        terms = fields.split()
        require(len(terms)%3 == 0, "invalid search")
        for i in range(0, len(terms), 3):
            dst, keyword, cond = terms[i:i+3]
            require(keyword == "if", "invalid search guard")
            out.append(f"{pad}  if({cond}): {dst}={index};")
    return "\n".join(out)


def compact(text: str, log: list) -> str:
    if '"' in text:
        return text
    text = tables(searches(text, log), log)
    text = re.sub(r"^( *)if\(1\) begin:(\w+)$", r"\1scope \2", text, flags=re.M)
    return re.sub(r"^( *)for\(genvar (\w+)=0;\2<("+LIMIT+r");\2\+\+\):$",
                  r"\1each \2=0..<\3:", text, flags=re.M)


def expand(text: str) -> str:
    if '"' in text:
        return text
    text = re.sub(r"^( *)scope (\w+)$", r"\1if(1) begin:\2", text, flags=re.M)
    text = re.sub(r"^( *)each (\w+)=0\.\.<("+LIMIT+r"):$",
                  r"\1for(genvar \2=0;\2<\3;\2++):", text, flags=re.M)
    return restore_tables(restore_searches(restore_lanes(text)))


def shared_inputs(parent: dict, child: dict, text: str) -> str:
    """Reuse only an identical subset of parent input ports and their bindings."""
    if not text.startswith("SV2 ") or child.get("children"):
        return text
    source = {p["name"]: p for p in parent["ports"] if p["direction"] == "In"}
    inputs = {p["name"]: p for p in child["ports"] if p["direction"] == "In"}
    if len(inputs) < 3 or not all(source.get(key) == value for key, value in inputs.items()):
        return text
    if not all(child["aliases"].get(k) == v for k, v in parent["aliases"].items() if v in inputs):
        return text
    if not all(parent["aliases"].get(k) == v for k, v in child["aliases"].items() if v in inputs):
        return text
    # Require the full child header. Local "in" annotations are not declarations here.
    from ._effects_format import expand_interfaces
    for line in text.splitlines():
        if line.startswith("IN "):
            if len(expand_interfaces(line).split()) != len(inputs)+1:
                return text
            inherited = "".join(" " + token for token in expand_interfaces(line).split()[1:]
                                if "=" in token)
            return text.replace("\n"+line+"\n", "\nIN from parent pins"+inherited+"\n", 1)
    return text


def driven_lanes(lines, text, ports):
    """Inline each output's total width before its only affine drive."""
    for p in ports:
        name = p["name"]
        if p["direction"] != "Out" or p["shape"] != f"[{p['bits']}]":
            continue
        decl = name + p["shape"]
        header = next((i for i,line in enumerate(lines) if line.startswith("OUT ") and decl in line.split()), None)
        if header is None:
            continue
        pattern = r"^( *)(?:assign |→)" + re.escape(name) + r"(?=\[)"
        if len(re.findall(pattern, text, flags=re.M)) != 1:
            continue
        text = re.sub(pattern, lambda m: m[1]+"out"+p["shape"]+" "+name, text, flags=re.M)
        lines[header] = " ".join(x for x in lines[header].split() if x != decl)
    return text


def restore_lanes(text: str) -> str:
    return re.sub(r"^( *)out\[\d+\] (\w+)\[", r"\1assign \2[", text, flags=re.M)
