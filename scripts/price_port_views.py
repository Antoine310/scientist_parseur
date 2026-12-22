"""Measure context bytes and offline tokens, excluding any model or API."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.port_reader import verify
from rtlprep.representation import digest, render
from scripts.check_port_views import MODES, check
from scripts.parent_context import lexical
from scripts.parent_panel import sources
from scripts.port_views import panel


def price(enc, buf):
    return dict(tokens=len(enc.encode_ordinary(buf.decode())), bytes=len(buf),
                sha256=sha256(buf).hexdigest())


def measure(enc, doc, mode, budget):
    def charge(rows):
        subset = dict(doc, records=rows)
        wire = render(subset, mode)
        verify(mode, wire, digest(subset))
        return price(enc, wire)

    rows = doc["records"]
    full = charge(rows)
    n = len(rows)
    sent = full
    if full["tokens"] > budget:
        n, sent = 0, None
        for i in range(1, len(rows)):
            candidate = charge(rows[:i])
            if candidate["tokens"] > budget:
                break
            n, sent = i, candidate
    return dict(full=full, sent=sent, delivered=n, omitted=len(rows)-n,
                refused=sum(bool(r["refusal"]) for r in rows[:n]))


def compare(enc, doc, budget=2048):
    groups = defaultdict(list)
    for r in doc["records"]:
        groups[r["instance"]].append(r)
    result = {}
    for path, rows in groups.items():
        subset = dict(doc, records=rows)
        result[path] = dict(count=len(rows), projection=digest(subset),
                            refused=sum(bool(r["refusal"]) for r in rows),
                            prices={m: measure(enc, subset, m, budget) for m in MODES})
    return dict(tokenizer="cl100k_base", budget=budget, scope=doc["scope"],
                projection=digest(doc), instances=result)


def benchmark(data, enc):
    result = {}
    for key in ("0", "1"):
        tag = int(key)
        doc = panel(data[key], tag)
        check(doc, tag)
        row = compare(enc, doc)
        files = sources(tag)
        row["R0"] = price(enc, encode({k: v.decode() for k, v in files.items()}))
        row["R1_by_module"] = {m: price(enc, encode(lexical(files, m)))
                               for m in sorted({r["module"] for r in doc["records"]})}
        for r in doc["records"]:
            row["instances"][r["instance"]]["module"] = r["module"]
        result[key] = row
    return result


if __name__ == "__main__":
    print(json.dumps(benchmark(json.loads(Path(sys.argv[1]).read_bytes()),
                               tokenizer(Path(sys.argv[2]))), sort_keys=True))
