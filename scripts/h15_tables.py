"""Lossless display of a scoped native report. No question or RTL input."""
from collections import defaultdict
from hashlib import sha256
import json

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


def symbol(value, names, reverse=False):
    if reverse:
        if isinstance(value, str):
            require(value[:1] in names and value[1:].isdigit(), "symbol")
            return [names[value[0]], int(value[1:])]
    else:
        if isinstance(value, list) and len(value) == 2 and type(value[1]) is int and value[1] >= 0:
            for tag, path in names.items():
                if value[0] == path:
                    return tag + str(value[1])
        require(not isinstance(value, str), "expected native symbol pair")
    return value


def port(row, reverse=False):
    result = row.copy()
    names = {"P": row["parent"], "C": row["instance"]}
    for key in ("producer_symbol", "consumer_symbol"):
        if key in row:
            result[key] = symbol(row[key], names, reverse)
    for key in ("readers", "writers"):
        if key in row:
            result[key] = [symbol(v, names, reverse) for v in row[key]]
    signal = row.get("signal")
    if isinstance(signal, str):
        prefix = names["P"] + "."
        if reverse:
            if signal.startswith("."):
                result["signal"] = prefix + signal[1:]
        else:
            require(not signal.startswith("."), "relative native signal")
            if signal.startswith(prefix):
                result["signal"] = "." + signal[len(prefix):]
    return result


def intern(pool, value):
    return pool.setdefault(encode(value), len(pool))


def tokens(value):
    if value and all(isinstance(s, str) and s and " " not in s for s in value):
        return " ".join(value)
    return value


def blocks(records, preferred):
    groups = defaultdict(list)
    for row in records:
        groups[tuple(sorted(row))].append(row)
    for fields, rows in groups.items():
        fixed = {k: rows[0][k] for k in fields if len({encode(r[k]) for r in rows}) == 1}
        keys = sorted(set(fields) - fixed.keys(), key=lambda k: (preferred.index(k)
                      if k in preferred else len(preferred), k))
        yield fixed, keys, [[row[k] for k in keys] for row in rows]


def render(doc: dict) -> str:
    """One header per block, shared fields followed by positional JSON rows."""
    lines = []

    def emit(tag, value):
        lines.append(tag + " " + encode(value).decode())

    def table(tag, rows, order):
        for fixed, columns, values in blocks(rows, order):
            emit(tag, [fixed, columns])
            lines.extend(encode(r).decode() for r in values)

    emit("META", {k: v for k, v in doc.items() if k not in ("items", "facts", "decisions")})
    ports = defaultdict(list)
    for i, row in enumerate(doc["items"]):
        require("_index" not in row, "reserved field")
        ports[row["instance"], row["direction"]].append(dict(port(row), _index=i))
    for rows in ports.values():
        table("PORT", rows, ["port", "signal", "source", "status", "width", "slot"])
    for owner, facts in sorted(doc["facts"].items()):
        emit("OWNER", owner)
        timing, guards, rows = {}, {}, []
        for key, fact in sorted(facts.items(), key=lambda pair: int(pair[0])):
            require(str(fact["slot"]) == key, "slot mismatch")
            row = fact.copy()
            for field in ("lhs", "rhs"):
                if field in fact:
                    require(isinstance(fact[field], list), "token array")
                    row[field] = tokens(fact[field])
            if "timing" in row:
                row["timing"] = intern(timing, row["timing"])
            if "guards" in row:
                row["guards"] = [intern(guards, g) for g in row["guards"]]
            rows.append(row)
        for tag, pool in (("TIMING", timing), ("GUARD", guards)):
            for raw, i in pool.items():
                emit(tag, [i, json.loads(raw)])
        table("FACT", rows, ["slot", "span", "lhs", "operator", "rhs", "guards", "timing"])
    for owner, decisions in sorted(doc["decisions"].items()):
        emit("DECISIONS", owner)
        grouped = defaultdict(list)
        for slot, decision in sorted(decisions.items()):
            grouped[encode(decision)].append(slot)
        for raw, slots in grouped.items():
            emit("DECISION", [slots, json.loads(raw)])
    return "\n".join(lines)


def restore(text: str, expected_digest: str | None = None) -> dict:
    """Reconstruct without a source tree, side dictionary or previous prompt."""
    ports, facts, decisions = {}, {}, {}
    lines = iter(text.split("\n"))
    head = next(lines)
    require(head.startswith("META "), "header")
    doc = json.loads(head[5:])
    owner = target = block = None
    pools = {}

    def lookup(tag, i):
        require(type(i) is int and 0 <= i < len(pools[tag]), "invalid reference")
        return pools[tag][i]

    for line in lines:
        if line.startswith("["):
            require(block is not None, "missing block")
            fixed, columns = block
            row = {**fixed, **dict(zip(columns, json.loads(line), strict=True))}
            if tag == "PORT":
                i = row.pop("_index")
                require(type(i) is int and i not in ports, "port ordinal")
                ports[i] = port(row, True)
            else:
                if "timing" in row:
                    row["timing"] = lookup("TIMING", row["timing"])
                if "guards" in row:
                    row["guards"] = [lookup("GUARD", i) for i in row["guards"]]
                for field in ("lhs", "rhs"):
                    if isinstance(row.get(field), str):
                        row[field] = row[field].split(" ")
                slot = str(row["slot"])
                require(slot not in facts[owner], "duplicate fact")
                facts[owner][slot] = row
            continue
        tag, payload = line.split(" ", 1)
        value = json.loads(payload)
        block = None
        if tag in ("PORT", "FACT"):
            block = value
        elif tag == "OWNER":
            owner = value
            facts[owner] = {}
            pools = {"TIMING": [], "GUARD": []}
        elif tag in pools:
            i, entry = value
            require(i == len(pools[tag]), "pool sequence")
            pools[tag].append(entry)
        elif tag == "DECISIONS":
            target = value
            decisions[target] = {}
        elif tag == "DECISION":
            slots, entry = value
            for slot in slots:
                require(slot not in decisions[target], "duplicate decision")
                decisions[target][slot] = entry
        else:
            raise ValueError("unknown tag")
    require(set(ports) == set(range(len(ports))), "port sequence")
    doc.update(items=[ports[i] for i in range(len(ports))], facts=facts, decisions=decisions)
    require(render(doc) == text, "noncanonical tables")
    if expected_digest is not None:
        require(sha256(encode(doc)).hexdigest() == expected_digest, "report digest")
    return doc
