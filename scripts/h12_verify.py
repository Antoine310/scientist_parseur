"""Offline preflight for the frozen H12 transcript, without a provider."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.h11_search import snapshot
from scripts.h12_messages import messages
from scripts.h12_oracle import BASE, oracle


def check_text(text, files, refs):
    current = None
    seen = set()
    for line in text.splitlines():
        if line in files:
            current = line
        elif current is not None:
            match = re.fullmatch(r"([1-9][0-9]*) (.*)", line)
            require(match is not None, "malformed line")
            n = int(match[1])
            require(n <= len(files[current]) and files[current][n-1] == match[2], "source mismatch")
            require((current, n) not in seen, "repeated line")
            seen.add((current, n))
    require(set(refs) <= seen, "missing citation")
    return len(seen)


def verify(reports, root, ranks):
    files, data = snapshot(reports, root)
    enc = tokenizer(ranks)
    scenarios = json.loads((BASE/"scenarios.json").read_bytes())
    plan = json.loads((BASE/"plan.json").read_bytes())
    require(len(plan) == len({p["sha"] for p in plan}) == 48, "population")
    counts = {}
    for j, (row, (i, arm, msg)) in enumerate(zip(plan, messages(files, data), strict=True)):
        require(i == j//4 and arm == "ABCD"[(i+j)%4], "schedule drift")
        require(dict(i=i, a=arm, n=len(enc.encode_ordinary(msg)),
                     sha=sha256(msg.encode()).hexdigest()) == row, "message drift")
        numbers = oracle(scenarios[i][1])[1]
        paths = ["core/cva6.sv"]*2 + ["core/frontend/frontend.sv"]*2
        n = check_text(msg, files, list(zip(paths, numbers, strict=True)))
        require(counts.setdefault(arm, n) == n, "selection drift")
    return counts


if __name__ == "__main__":
    print(verify(*map(Path, sys.argv[1:])))
