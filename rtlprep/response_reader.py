"""Independent reader for trusted offline response_pool_v1 contexts."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json

from .native_ledger import require


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def rebuild(packet: dict, expected_digest: str) -> list[dict]:
    """The caller supplies a trusted digest of the original answer list."""
    require(isinstance(packet, dict) and set(packet) == {
        "format", "sha256", "legend", "pool", "answers"}, "packet shape")
    require(packet["format"] == "response_pool_v1" and packet["sha256"] == expected_digest,
            "foreign packet")
    require(packet["legend"] == "Replace each $ref object with pool[index] (zero based). Preserve order.",
            "wrong legend")
    pool = packet["pool"]
    rows = packet["answers"]
    require(type(pool) is list and type(rows) is list and rows, "bad tables")
    used = Counter()

    def visit(value, literal=False):
        if type(value) is list:
            return [visit(x, literal) for x in value]
        if type(value) is dict:
            if "$ref" in value:
                index = value["$ref"]
                require(not literal and len(value) == 1 and type(index) is int
                        and 0 <= index < len(pool), "invalid reference")
                used[index] += 1
                return deepcopy(pool[index])
            require(all(type(k) is str for k in value), "non-string key")
            return {k: visit(v, literal) for k, v in value.items()}
        require(value is None or type(value) in (str, bool, int), "invalid scalar")
        return value

    visit(pool, True)
    keys = [canonical(x) for x in pool]
    require(keys == sorted(set(keys)) and all(len(k) >= 64 for k in keys), "invalid dictionary")
    result = visit(rows)
    require(all(type(r) is dict for r in result), "invalid answer")
    require(all(used[i] >= 2 for i in range(len(pool))), "orphan or singleton")
    require(sha256(canonical(result)).hexdigest() == expected_digest, "answer drift")
    return result


def parse(raw: bytes, mode: str) -> dict:
    """Parse an offline presentation before validation with rebuild."""
    def strict(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate key")
        return dict(pairs)

    def decode(buf):
        return json.loads(buf, object_pairs_hook=strict)

    if mode == "json":
        return decode(raw)
    if mode == "table":
        doc = decode(raw)
        require(set(doc) == {"format", "sha256", "legend", "pool", "columns", "rows", "rule"}
                and doc.pop("rule") == "Row starts with zero-based columns index followed by values.",
                "table schema")
        schemas = doc.pop("columns")
        require(all(isinstance(keys, list) and all(type(k) is str for k in keys)
                    and keys == sorted(set(keys)) for keys in schemas), "columns")
        answers = []
        for row in doc.pop("rows"):
            require(type(row) is list and row and type(row[0]) is int and 0 <= row[0] < len(schemas),
                    "row shape")
            answers.append(dict(zip(schemas[row[0]], row[1:], strict=True)))
        require(schemas == [list(t) for t in sorted({tuple(sorted(a)) for a in answers})],
                "noncanonical columns")
        return dict(doc, answers=answers)
    require(mode in ("text", "hybrid"), "format")
    header, *lines = raw.split(b"\n")
    prefix, data = header.split(b" ", 1)
    require(prefix == mode.encode(), "mode")
    doc = decode(data)
    require(set(doc) == {"format", "sha256", "legend"}, "header")
    pool, answers = [], []
    for line in lines:
        if line.startswith(b'"'):
            require(mode == "text" and answers, "unexpected field")
            name, value = line.split(b"\t", 1)
            key = decode(name)
            require(type(key) is str and key not in answers[-1], "repeated field")
            answers[-1][key] = decode(value)
        elif line.startswith(b"pool "):
            require(not answers and line.startswith(f"pool {len(pool)} ".encode()), "pool order")
            pool.append(decode(line.split(b" ", 2)[2]))
        else:
            label = f"answers {len(answers)}".encode()
            if mode == "text":
                require(line == label, "answer order")
                answers.append({})
            else:
                require(line.startswith(label+b" "), "answer order")
                answers.append(decode(line[len(label)+1:]))
    return dict(doc, pool=pool, answers=answers)
