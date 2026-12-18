"""Independent reader for the experimental ports/1 wire formats."""
from hashlib import sha256
import json

from rtlprep.native_ledger import require


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def parse(buf):
    obj = json.loads(buf)
    require(canonical(obj) == buf, "duplicate or noncanonical JSON")
    return obj


def lookup(pool, i):
    require(type(i) is int and 0 <= i < len(pool), "bad reference")
    return pool[i]


def unpack(mode, buf):
    if mode == "R2":
        return parse(buf)
    if mode == "R3":
        schema, scope, columns = parse(buf)
        values = {}
        for key, (pool, indices) in columns.items():
            require(set(indices) == set(range(len(pool))), "unused column entry")
            values[key] = [lookup(pool, i) for i in indices]
        rows = [dict(zip(values, row)) for row in zip(*values.values(), strict=True)]
    elif mode == "R4":
        meta, names, *lines = buf.split(b"\n")
        schema, scope = parse(meta)
        keys = names.decode().split("\t")
        require(len(set(keys)) == len(keys), "duplicate column")
        rows = [dict(zip(keys, map(parse, line.split(b"\t")), strict=True)) for line in lines]
    elif mode == "R5":
        meta, *blocks = buf.split(b"\n\n")
        schema, scope = parse(meta)
        rows = []
        for block in blocks:
            row = {}
            for line in block.decode().split("\n"):
                key, raw = line.split(" = ", 1)
                require(key not in row, "duplicate field")
                row[key] = parse(raw.encode())
            rows.append(row)
    elif mode in ("R6", "R9"):
        data = parse(buf)
        schema, scope = data.pop("schema"), data.pop("scope")
        rows = []
        if mode == "R6":
            nodes = data.pop("nodes")
            for p, c, r in data.pop("parent_child_ports"):
                require(not {"parent", "instance"}.intersection(r), "shadowed node")
                rows.append(dict(r, parent=lookup(nodes, p), instance=lookup(nodes, c)))
            require(nodes == sorted({r[k] for r in rows for k in ("parent", "instance")}),
                    "vertex set")
        else:
            excerpts = data.pop("rtl")
            for i, r in data.pop("relations"):
                require("excerpt" not in r, "shadowed excerpt")
                rows.append(dict(r, excerpt=lookup(excerpts, i)))
            require(list(dict.fromkeys(r["excerpt"] for r in rows)) == excerpts, "excerpt set")
            summary = dict(ports=len(rows), instances=len(set(r["instance"] for r in rows)),
                           refused=sum(r["refusal"] is not None for r in rows))
            require(canonical(summary) == canonical(data.pop("summary")), "summary drift")
        require(not data, "unexpected fields")
    else:
        raise ValueError("unknown mode")
    return dict(schema=schema, scope=scope, records=rows)


def verify(mode, buf, expected_sha):
    try:
        doc = unpack(mode, buf)
        require(doc["schema"] == "ports/1" and sha256(canonical(doc)).hexdigest() == expected_sha,
                "projection drift")
        return doc
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("invalid view") from exc
