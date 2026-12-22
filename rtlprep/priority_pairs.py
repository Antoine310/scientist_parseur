"""Lossless pairing of scalar value and writer equations in the H20 binary subset."""
import re

from .native_ledger import require


def _branch(text: str) -> tuple[str, str, str]:
    """Split only the outer fully parenthesized conditional. Leave inner ternaries intact."""
    require(text.startswith("(") and text.endswith(")"), "missing branch")
    depth, question, colon = 0, None, None
    for i, char in enumerate(text[1:-1], 1):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            require(depth >= 0, "unbalanced branch")
        elif depth == 0 and char in "?:":
            require(text[i-1:i+2] == " "+char+" ", "noncanonical separator")
            if char == "?":
                require(question is None, "ambiguous predicate")
                question = i
            else:
                require(question is not None and colon is None, "ambiguous alternative")
                colon = i
    require(depth == 0 and question and colon, "missing delimiter")
    parts = text[1:question-1], text[question+2:colon-1], text[colon+2:-1]
    require(all(parts), "empty alternative")
    return parts


def pair(name: str, value: str, line: str) -> str:
    """Stop when the writer is fixed, even if the data expression is conditional."""
    require(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", name), "bad signal")
    require(value and line and len(value)+len(line) <= 131072 and
            not any(ch in value+line for ch in ("@", ";", "=>", "\n", "\r")), "pair alphabet")
    parts = []
    work = 0
    while not re.fullmatch(r"[1-9][0-9]{0,8}", line):
        work += len(value)+len(line)
        require(work <= 2**22 and len(parts) < 4095, "pair budget")
        predicate, anchor, line = _branch(line)
        condition, yes, value = _branch(value)
        require(predicate == condition and re.fullmatch(r"[1-9][0-9]{0,8}", anchor),
                "different guard or invalid line")
        parts.append(f"{predicate}=>{yes}@{anchor}")
    return name+"="+";".join([*parts, value+"@"+line])


def factor(message: str) -> str:
    """Pack only a trailing series of H20 assignments. An explicit RTL fallback stays intact."""
    require(message.endswith("\n") and "\r" not in message and len(message) <= 2**20, "message boundary")
    if "\n\nRepli RTL, règle indisponible.\n" in message:
        return message
    rows = message[:-1].split("\n")
    pairs, names, style = [], set(), None
    while len(rows) >= 3 and rows[-1].startswith("ligne"):
        source, anchor = rows[-2:]
        name, sep, data = source.partition(" = ")
        label, eq, site = anchor.partition(" = ")
        require(sep and eq and data.endswith(";") and site.endswith(";")
                and name not in names and label in ("ligne", "ligne_"+name), "unpaired output")
        names.add(name)
        mode = "ligne" if label == "ligne" else "ligne_sortie"
        require(style is None or style == mode == "ligne_sortie", "inconsistent labels")
        style = mode
        pairs.append(pair(name, data[:-1], site[:-1]))
        del rows[-2:]
    require(pairs and rows and not any(r.startswith("ligne") for r in rows), "missing output")
    legend = f"Première garde vraie, sinon dernier choix. Valeur@{style}."
    result = "\n".join([*rows, legend, *reversed(pairs)])+"\n"
    require(len(result) <= 2**20, "packed message limit")
    return result
