"""Network-free preflight. No provider, credential, retry or inference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.h_cost import ARMS, MARGIN, RATES, count, estimate
from scripts.h_matrix import emit, trials
from scripts.h_receipt import audit

DISTINCT = tuple(m for m in ARMS if m != "R1")
CHILD = """
import hashlib, json, os, sys
buf = sys.stdin.buffer.read()
obj = json.loads(buf)
assert not os.listdir()
assert set(obj) in ({"source","stimulus","instructions","format"},
                    {"source","stimulus","instructions","format","guide"})
assert set(obj["stimulus"]) == {"initial","steps"}
assert all(set(v) == {"a","b","d"} for v in obj["stimulus"]["steps"])
print(hashlib.sha256(buf).hexdigest())
"""


def isolated(raw):
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run([sys.executable, "-I", "-S", "-c", CHILD], input=raw,
                                cwd=work, env={}, capture_output=True, timeout=10)
    require(result.returncode == 0 and result.stdout.strip() == sha256(raw).hexdigest().encode(),
            "isolated receipt")


def order(index):
    start = index % len(DISTINCT)
    return DISTINCT[start:]+DISTINCT[:start]


def reserve(rate, lengths, *, output, cap, per_trial, total):
    """Integer preflight only. Never spend the reservation."""
    require(all(type(v) is int and v > 0 for v in (output, cap, per_trial, total))
            and cap <= rate.input_cap and output <= rate.output_cap, "bounds")
    charged = 0
    seen = set()
    for key, n in lengths:
        require(key not in seen, "duplicate reservation")
        seen.add(key)
        charge = estimate(rate, n, output)
        require(n + MARGIN <= cap, "input ceiling")
        require(charge <= per_trial, "trial ceiling")
        require(charged + charge <= total, "campaign ceiling")
        charged += charge
    require(bool(seen), "empty run")
    return charged


def rehearse(legacy, extension, ranks):
    audit(legacy, extension)
    enc = tokenizer(ranks)
    lengths, fingerprints = [], {}
    for offset, root in enumerate((legacy, extension)):
        matrix = {}
        for trial in trials(root):
            key = trial["index"], trial["mode"]
            require(key not in matrix and trial["raw"] and not trial["missing"], "coverage")
            matrix[key] = trial["raw"]
        require(len(matrix) == 32*len(ARMS), "stratum size")
        for i in range(32):
            require(matrix[i, "R0"] == matrix[i, "R1"], "unverified alias")
            require(len({matrix[i, m] for m in DISTINCT}) == len(DISTINCT), "unexpected alias")
            for mode in order(32*offset+i):
                raw = emit(root, mode, i)
                require(raw == matrix[i, mode], "emission drift")
                trial_id = offset, i, mode
                fingerprints[trial_id] = sha256(raw).digest()
                lengths.append((trial_id, count(enc, raw)))
    require(len(lengths) == 384, "schedule")
    reservations = {}
    for model, rate in RATES.items():
        limit = 2048*rate.input_rate + 512*rate.output_rate
        reservations[model] = reserve(rate, lengths, output=512, cap=2048,
                                      per_trial=limit, total=384*limit)
    require(sum(reservations.values()) <= 4_000_000_000, "joint dry-run ceiling")
    for (offset, i, mode), n in lengths:
        raw = emit((legacy, extension)[offset], mode, i)
        require(sha256(raw).digest() == fingerprints[offset, i, mode]
                and count(enc, raw) == n, "message drift")
        isolated(raw)
    return dict(local_messages=len(lengths), tokens=sum(n for _, n in lengths),
                max_with_margin=max(n for _, n in lengths)+MARGIN, nano_usd=reservations)


def public():
    rate = RATES["Terra"]
    price = estimate(rate, 100, 512)
    rows = [(0, 100), (1, 100)]
    refused = []
    for name, cap, per, total in [("input", 163, price, price*2),
                                  ("trial", 164, price-1, price*2),
                                  ("total", 164, price, price*2-1)]:
        try:
            reserve(rate, rows, output=512, cap=cap, per_trial=per, total=total)
        except ValueError:
            refused.append(name)
    require(len(refused) == 3, "budget leakage")
    rotations = [Counter(order(i)[j] for i in range(64)) for j in range(len(DISTINCT))]
    require(all(set(r.values()) == {10, 11} and set(r) == set(DISTINCT) for r in rotations),
            "order imbalance")
    return dict(synthetic_rejections=refused, positions=rotations)


if __name__ == "__main__":
    if sys.argv[1] == "--private":
        print(json.dumps(rehearse(*map(Path, sys.argv[2:])), sort_keys=True))
    else:
        print(json.dumps(public(), sort_keys=True))
