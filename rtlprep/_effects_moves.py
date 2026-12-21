"""Lossless regrouping of one-shot transfer requests with clocked effects."""
from __future__ import annotations

from collections import Counter
import re

from ._effects_sv import require


# Flattened words are always paired by position. No action may depend on the
# pulse except its own clocked guard. An else-if chain is one priority group.
NAME = r"[a-zA-Z_]\w*"
TUPLE = r"\{" + NAME + r"(?:," + NAME + r")+\}"
COPY = TUPLE + "<=" + TUPLE + ";"
GATED = re.compile(r"( *)(else )?if\((" + NAME + r")\): (" + COPY + ")")
REQUEST = re.compile(r"\b(" + NAME + r")⇒(" + COPY + ")")


def moves(text: str, private: set[str], log: list) -> str:
    """Require one declaration, default, set and use per private scalar request."""
    if '"' in text or "⇒" in text or not private:
        return text
    lines = text.splitlines()
    counts = Counter(re.findall(r"[\w$]+", text))
    for k, line in enumerate(lines):
        match = re.fullmatch(r"( *)@(\+\w+):", line)
        if not match:
            continue
        pad = match[1]
        nested = pad + "  "
        j = k-1
        while j > 0 and lines[j].startswith(nested):
            j -= 1
        if j <= 0 or lines[j] != pad + "@*:" or j+2 >= k:
            continue
        start = k+1
        while start < len(lines) and lines[start].startswith(nested) and not GATED.fullmatch(lines[start]):
            start += 1
        end, gates = start, []
        while end < len(lines):
            gate = GATED.fullmatch(lines[end])
            if not gate or gate[1] != nested:
                break
            gates.append(gate)
            end += 1
        if len(gates) < 2 or gates[0][2] or (end < len(lines) and lines[end].lstrip().startswith("else")):
            continue
        transfers = {g[3]: g[4] for g in gates}
        if len(transfers) != len(gates) or any(t not in private or counts[t] != 4 for t in transfers):
            continue
        block = "\n".join(lines[j+2:k])
        ordered = [t for t in re.findall(r"\b(" + NAME + r")=1;", block) if t in transfers]
        if len(ordered) != len(gates) or set(ordered) != transfers.keys():
            continue
        zeros = "".join(t+"=0;" for t in ordered)
        if not lines[j+1].endswith(";" + zeros):
            continue
        decl = next((h for h in range(j-1, -1, -1) if lines[h].startswith(pad+"reg ")), None)
        tail = " " + " ".join(ordered)
        if decl is None or not lines[decl].endswith(tail) or lines[decl] == pad+"reg"+tail:
            continue
        groups = "".join((" else " if g[2] else ",") + g[3] for g in gates)[1:]
        lines[decl] = lines[decl][:-len(tail)]
        lines[j+1] = lines[j+1][:-len(zeros)]
        for h in range(j+2, k):
            lines[h] = re.sub(r"\b(" + NAME + r")=1;", lambda m:
                              m[1]+"⇒"+transfers[m[1]] if m[1] in transfers else m[0], lines[h])
        lines[start:end] = [nested + "take " + groups] + [""] * (end-start-1)
        log.append(dict(reason="guarded transfers", requests=ordered, clock=match[2],
                        priority=groups, effects=transfers))
    return "\n".join(x for x in lines if x)


def restore(text: str) -> str:
    if "⇒" not in text or '"' in text:
        return text
    lines = text.splitlines()
    pending, declaration, defaults = {}, None, None
    for i, line in enumerate(lines):
        if line.lstrip().startswith("reg "):
            declaration = i
        if line.strip() == "@*:":
            defaults = i+1

        def request(m):
            require(m[1] not in pending, "duplicate transfer")
            pending[m[1]] = m[2]
            return m[1] + "=1;"

        lines[i] = REQUEST.sub(request, line)
        take = re.fullmatch(r"( +)take (\w+(?:(?: else |,)\w+)*)", line)
        if not take or not pending:
            continue
        require(declaration is not None and defaults is not None and declaration < defaults < i,
                "transfer without source")
        actions = []
        lines[declaration] += " " + " ".join(pending)
        lines[defaults] += "".join(t + "=0;" for t in pending)
        for group in take[2].split(","):
            for index, key in enumerate(group.split(" else ")):
                require(key in pending, "unresolved transfer")
                actions.append(take[1] + ("else " if index else "") + f"if({key}): " + pending.pop(key))
        require(not pending, "unused transfer")
        lines[i] = "\n".join(actions)
    require(not pending, "unmatched transfer")
    return "\n".join(lines)
