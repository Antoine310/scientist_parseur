"""Experimental, reversible port projections. No inference of signal behavior."""
from hashlib import sha256

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


def digest(value):
    return sha256(encode(value)).hexdigest()


def project(scope, records):
    rows = sorted(records, key=lambda row: (row["instance"], row["port"]))
    require(scope and rows and len({(r["instance"], r["port"]) for r in rows}) == len(rows),
            "empty or duplicate port occurrence")
    for row in rows:
        require(row.keys() == rows[0].keys() and row["instance"] and row["port"]
                and row["direction"] in ("In", "Out", "InOut"), "record shape")
        require(bool(row["signal"]) != bool(row["refusal"]), "binding or refusal required")
        require(row["signal"] or row["selection"] is None, "selection on refusal")
        if row["source"] is None:
            require(row["refusal"] == "no_expression" and row["excerpt"] is None, "missing source")
            continue
        require(len(row["source"]) == 3 and row["source"][0] and row["source"][1] > 0,
                "source locator")
    return dict(schema="ports/1", scope=scope, records=rows)


def render(doc, mode):
    if mode == "R2":
        return encode(doc)
    if mode == "R3":
        # Pool repeated values per column. Negative index sentinels are forbidden.
        columns = {}
        for key in sorted(doc["records"][0]):
            values = [row[key] for row in doc["records"]]
            ids = {}
            indices = [ids.setdefault(encode(v), len(ids)) for v in values]
            pool = [None] * len(ids)
            for i, v in zip(indices, values):
                pool[i] = v
            columns[key] = [pool, indices]
        return encode([doc["schema"], doc["scope"], columns])
    rows = doc["records"]
    keys = sorted(rows[0])
    header = encode([doc["schema"], doc["scope"]])
    if mode == "R4":
        lines = [header, b"\t".join(k.encode() for k in keys)]
        lines.extend(b"\t".join(encode(r[k]) for k in keys) for r in rows)
        return b"\n".join(lines)
    if mode == "R5":
        blocks = [b"\n".join(k.encode()+b" = "+encode(r[k]) for k in keys) for r in rows]
        return b"\n\n".join([header, *blocks])
    if mode == "R6":
        nodes = sorted({r[key] for r in rows for key in ("parent", "instance")})
        ids = {v: i for i, v in enumerate(nodes)}
        edges = [[ids[r["parent"]], ids[r["instance"]],
                  {k: r[k] for k in keys if k not in ("parent", "instance")}] for r in rows]
        return encode(dict(schema=doc["schema"], scope=doc["scope"],
                           nodes=nodes, parent_child_ports=edges))
    if mode == "R9":
        excerpts = {}
        relations = []
        for r in rows:
            ref = excerpts.setdefault(r["excerpt"], len(excerpts))
            relations.append([ref, {k: r[k] for k in keys if k != "excerpt"}])
        summary = dict(ports=len(rows), instances=len({r["instance"] for r in rows}),
                       refused=sum(bool(r["refusal"]) for r in rows))
        return encode(dict(schema=doc["schema"], scope=doc["scope"],
                           summary=summary, relations=relations, rtl=list(excerpts)))
    raise ValueError("unknown representation")
