"""Read-only replay of one campaign. Emit metrics only, no API requests."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h11_messages import messages
from scripts.h11_score import BASE, grade, keys
from scripts.h11_search import snapshot
from scripts.rq3_api import execute
from scripts.rq3_standard import Standard


def replay(reports, root, folder, phase):
    require(phase in ("pilot", "all"), "phase")
    items = list(messages(*snapshot(reports, root)))
    answers = list(keys(root))
    plan = json.loads((BASE/"plan.json").read_bytes())
    require(len(items) == len(plan) == 48, "plan")
    totals = [0, 0]
    ids = set()
    for pos, ((i, arm, msg, _), row) in enumerate(zip(items, plan)):
        part = int(pos >= 4)
        if part and phase == "pilot":
            break
        digest = sha256(msg.encode()).hexdigest()
        require((row["i"], row["a"], row["sha"]) == (i, arm, digest), "message drift")
        tag = str(i)+arm
        n = json.loads((folder/("count"+tag)).read_bytes())["input_tokens"]
        require(type(n) is int and 0 < n <= 110000, "input ceiling")
        api = Standard("gpt-6.1-terra", simulated=False)
        api.name = "h11-standard"
        api.tariff = replace(api.tariff, input_cap=n, output_cap=1024)
        budget = api.tariff.reservation
        require(totals[part]+budget <= (440000000, 3100000000)[part], "phase reservation")
        run = execute(folder/("db"+tag), [(str(i), arm, dict(id=digest, text=msg))],
                      api, budget, "audit")
        r, = run["records"]
        require(r["response_id"] not in ids and r["input_tokens"] == n, "receipt drift")
        ids.add(r["response_id"])
        totals[part] += r["cost_nusd"]
        score = grade(r["raw"].encode() if r["status"] == "response" else b"", answers[i])
        yield dict(i=i, arm=arm, **score, **{k: r[k] for k in (
            "input_tokens", "output_tokens", "reasoning_tokens", "cost_nusd", "generation_ns", "status")})


if __name__ == "__main__":
    print(json.dumps(list(replay(*map(Path, sys.argv[1:4]), sys.argv[4])), indent=2))
