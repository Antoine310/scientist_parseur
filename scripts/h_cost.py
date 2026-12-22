"""Private aggregate estimates in integer nano-USD, no provider connection."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.h_matrix import trials
from scripts.h_receipt import audit
from scripts.h_views import ARMS
from scripts.rq3_responses import Tariff

# Same historical price assumptions as rq3_standard.py. Scenario caps differ.
SOURCE = "2026-12-16 historical standard short"
RATES = {"Sol": Tariff(SOURCE, 2000, 100, 10000, 8192, 2048),
         "Terra": Tariff(SOURCE, 1000, 50, 5000, 8192, 2048)}
MARGIN = 64


def estimate(rate, tokens, output):
    require(type(tokens) is int and tokens > 0 and type(output) is int
            and 0 < output <= rate.output_cap, "scenario")
    return (tokens+MARGIN)*rate.input_rate + output*rate.output_rate


def count(enc, raw):
    return len(enc.encode_ordinary(raw.decode()))


def measure(rows, enc):
    modes = {m: dict(build_ns=0, render_ns=0, tokens=0, unavailable=0, incomplete=0,
                     above_2048=0, above_8192=0, duplicates=0) for m in ARMS}
    seen, keys = set(), set()
    unique = []
    for row in rows:
        mode, i, raw = row["mode"], row["index"], row["raw"]
        require((mode, i) not in keys, "duplicate trial")
        keys.add((mode, i))
        m = modes[mode]
        for k in ("build_ns", "render_ns"):
            m[k] += row[k]
        if raw is None:
            m["unavailable"] += 1
            continue
        m["incomplete"] += int(bool(row["missing"]))
        n = count(enc, raw)
        m["tokens"] += n
        for b in (2048, 8192):
            m[f"above_{b}"] += int(n > b)
        identity = i, sha256(raw).digest()
        if identity in seen:
            m["duplicates"] += 1
        else:
            seen.add(identity)
            unique.append(n)
    require(keys == {(m, i) for m in ARMS for i in range(32)}, "population")
    return dict(modes=modes, distinct=len(unique), input_tokens=sum(unique),
                cap_exceeded=sum(n+MARGIN > 8192 for n in unique),
                nano_usd={name: {str(limit): sum(estimate(rate, n, limit) for n in unique)
                                 for limit in (512, 2048)} for name, rate in RATES.items()})


def run(legacy, extension, ranks):
    audit(legacy, extension)
    enc = tokenizer(ranks)
    return {k: measure(trials(root), enc) for k, root in (("7E", legacy), ("H", extension))}


if __name__ == "__main__":
    if sys.argv[1] == "--private":
        print(json.dumps(run(*map(Path, sys.argv[2:])), sort_keys=True))
    else:
        print(json.dumps({k: estimate(v, 1000, 512) for k, v in RATES.items()}, sort_keys=True))
