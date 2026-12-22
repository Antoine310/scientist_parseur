"""Lossless grouping of consecutive iterations in an already checked priority rule."""
from itertools import groupby
import json

from .native_ledger import require
from .operator_lookup import encode


def expand(row: list) -> list[dict]:
    slot, _, sequence, index, tests, value = row
    if isinstance(sequence, list):
        start, end = sequence
        require(type(start) is int and type(end) is int and 0 < abs(start-end) < 256, "iteration range")
        step = 1 if start < end else -1
        iterations = range(start, end+step, step)
    else:
        require(sequence is None or type(sequence) is int, "iteration type")
        iterations = [sequence]
    events = []
    for i in iterations:
        def resolve(expr):
            return expr.replace("@", str(i)) if isinstance(expr, str) else expr
        events.append(dict(slot=slot, iteration=i, index=i if index == "@" else resolve(index),
                           tests=[resolve(expr) for expr in tests], value=resolve(value)))
    return events


def group(events: list, writes: dict):
    """Factor only if every binding regenerates all fields in the same order."""
    for slot, block in groupby(reversed(events), key=lambda r: r["slot"]):
        run = list(block)
        pos = writes[str(slot)]["span"][0][1:]
        start, end = run[0]["iteration"], run[-1]["iteration"]
        if (len(run) > 1 and type(start) is int and type(end) is int
                and 0 < abs(start-end) == len(run)-1 < 256):
            def pattern(expr):
                return expr.replace(f"[{start}]", "[@]") if isinstance(expr, str) else expr
            first = run[0]
            address = first["index"]
            if not all(e["index"] == address for e in run):
                address = "@" if address == start else pattern(address)
            row = [slot, pos, [start, end], address,
                   [pattern(t) for t in first["tests"]], pattern(first["value"])]
            if encode(expand(row)) == encode(run):
                yield row
                continue
        for e in run:
            yield [slot, pos, e["iteration"], e["index"], e["tests"], e["value"]]


def title(rule: dict) -> list[str]:
    return [
        f'{rule["instance"]} · {rule["file"]} · processus #{rule["process"]}',
        f'Configuration {rule["configuration_id"]} · population {rule["population_sha256"]}',
        "Bloc combinatoire binaire isolé. Pour chaque cellule, première écriture applicable, sans front.",
        "CIBLE [nom,cellules,largeur en bits]. Ligne [slot,[ligne,colonne],@,adresse,conditions,valeur].",
        "@ parcourt [début,fin] inclus dans le sens écrit. null = hors boucle. "
        "Exiger adresse égale à la cellule et toutes les conditions. [] = vrai.",
    ]


def restore(text: str, rule: dict) -> dict:
    """Compare visible alternatives, including their provenance, against the entire event table."""
    lines = text.splitlines()
    heading = title(rule)
    require(lines[:len(heading)] == heading, "identity or legend")
    result, current = {}, None
    for line in lines[len(heading):]:
        if line.startswith("CIBLE "):
            name, cells, width = json.loads(line[6:])
            require(name not in result and name in rule["targets"], "foreign or duplicate target")
            expected = rule["targets"][name]
            require(encode([cells, width]) == encode([expected["cells"], expected["width"]]), "shape")
            current = result[name] = []
        else:
            require(current is not None, "orphan alternative")
            entry = json.loads(line)
            require(type(entry[0]) is int and str(entry[0]) in rule["writes"], "write key")
            pos = rule["writes"][str(entry[0])]["span"][0][1:]
            require(encode(entry[1]) == encode(pos), "write position")
            current.extend(expand(entry))
            require(len(current) <= 4096, "display budget")
    require(result.keys() == rule["targets"].keys(), "target inventory")
    for name, events in result.items():
        events.reverse()
        require(encode(events) == encode(rule["targets"][name]["events"]), "event mismatch")
    return result


def display(rule: dict) -> str:
    lines = title(rule)
    for name, item in rule["targets"].items():
        lines.append("CIBLE "+encode([name, item["cells"], item["width"]]).decode())
        lines.extend(encode(r).decode() for r in group(item["events"], rule["writes"]))
    text = "\n".join(lines)
    restore(text, rule)
    return text
