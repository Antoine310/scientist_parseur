"""Independent, standard-library-only reader for a complete paired H27 message."""
from hashlib import sha256
import re


def expand(message: str, expected_sha256: str) -> str:
    """Recover the exact R message or reject it. The external pin includes question and scope."""
    if len(message) > 2**20 or not message.endswith("\n") or "\r" in message:
        raise ValueError("invalid envelope")
    lines = message[:-1].split("\n")
    prefix = "Première garde vraie, sinon dernier choix. Valeur@"
    headers = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if not headers:
        if "\n\nRepli RTL, règle indisponible.\n" not in message:
            raise ValueError("neither pairs nor fallback")
        recovered = message
    else:
        i, = headers
        tag = lines[i][len(prefix):]
        if i == 0 or i+1 == len(lines) or tag not in ("ligne.", "ligne_sortie."):
            raise ValueError("missing pair header")
        output, seen = lines[:i], set()
        for row in lines[i+1:]:
            name, sep, body = row.partition("=")
            if not sep or name in seen or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", name):
                raise ValueError("ambiguous output")
            seen.add(name)
            cells = body.split(";")
            if len(cells) > 4096:
                raise ValueError("pair budget")
            values, sites = [], []
            for j, cell in enumerate(cells):
                expr, anchor = cell.split("@")
                if not re.fullmatch("[1-9][0-9]{0,8}", anchor):
                    raise ValueError("noncanonical source line")
                if j+1 < len(cells):
                    guard, expr = expr.split("=>")
                    if not guard:
                        raise ValueError("empty guard")
                    values.append("("+guard+" ? "+expr+" : ")
                    sites.append("("+guard+" ? "+anchor+" : ")
                else:
                    if "=>" in expr:
                        raise ValueError("no default")
                    values.append(expr)
                    sites.append(anchor)
                if not expr:
                    raise ValueError("empty value")
            end = ")" * (len(cells)-1) + ";"
            label = "ligne" if tag == "ligne." else "ligne_"+name
            output.extend([name+" = "+"".join(values)+end, label+" = "+"".join(sites)+end])
        if tag == "ligne." and len(seen) != 1:
            raise ValueError("shared line label")
        recovered = "\n".join(output)+"\n"
    if sha256(recovered.encode()).hexdigest() != expected_sha256:
        raise ValueError("changed reference")
    return recovered
