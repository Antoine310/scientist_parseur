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
        require(len(row["source"]) == 3 and row["source"][0] and row["source"][1] > 0,
                "source locator")
    return dict(schema="ports/1", scope=scope, records=rows)


def render(doc, mode):
    if mode == "R2":
        return encode(doc)
    raise ValueError("unknown representation")
