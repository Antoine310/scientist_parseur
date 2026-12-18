"""Read-only scoring of frozen H10 ledgers. Emit aggregates only."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h_preflight import BUDGET, INPUT, OUTPUT, audit, schedule
from scripts.h_rehearsal import DISTINCT
from scripts.h_score import grade, parse_json, terminal, vector
from scripts.h_verify import profile, records
from scripts.rq3_api import execute
from scripts.rq3_standard import Standard


def adapter(model):
    api = Standard(model, simulated=False)
    api.name = "h10-openai-standard"
    api.tariff = replace(api.tariff, input_cap=INPUT, output_cap=OUTPUT)
    return api


def diagnostic(task, oracle, raw, status):
    """Post hoc diagnostic only. Never change the strict grade."""
    if task["initial"] is not None or status != "invalid":
        return False, False
    try:
        obj = parse_json(raw)
    except (ValueError, RecursionError):
        return False, False
    if type(obj) is not dict or set(obj) != {"trace", "witnesses", "support"} or obj["trace"] != [None]:
        return False, False
    states = obj["witnesses"]
    return True, vector(states, 2) and len({terminal(task, oracle["table"], x) for x in states}) == 2


def paired(rows, baseline):
    require(rows.keys() == baseline.keys() and rows, "unpaired")
    counts = Counter()
    families = Counter()
    sizes = Counter()
    successes = Counter()
    for key, row in rows.items():
        ref = baseline[key]
        require(ref["family"] == row["family"], "family mismatch")
        delta = int(row["exact"]) - int(ref["exact"])
        families[row["family"]] += delta
        sizes[row["family"]] += 1
        successes[row["family"]] += int(row["exact"])
        for attr in ("missing", "extra"):
            if row[attr] is not None:
                counts[attr+"_lines"] += row[attr]
                counts[attr+"_cases"] += int(row[attr] > 0)
        counts["wins"] += delta > 0
        counts["losses"] += delta < 0
        for flag in ("exact", "trace", "justified", "terminal", "complete_support"):
            counts[flag] += row[flag]
        counts[row["status"]] += 1
        counts["posthoc_null_array"] += row["null_array"]
        counts["posthoc_distinct_finals"] += row["distinct_finals"]
        counts["truncated"] += row["transport"] == "budget_exceeded"
        counts["refusal"] += row["transport"] == "service_refusal"
        for field in ("input_tokens", "output_tokens", "cost_nusd", "generation_ns"):
            counts[field] += row[field]
    counts["total_tokens"] = counts["input_tokens"] + counts["output_tokens"]
    counts["families"] = len(families)
    counts["family_exact_rate"] = sum(successes[k]/n for k, n in sizes.items())/len(sizes)
    counts["better"] = sum(d > 0 for d in families.values())
    counts["worse"] = sum(d < 0 for d in families.values())
    counts["n"] = len(rows)
    return dict(counts)


def report(roots, folder):
    audit(*roots)
    cases = schedule(roots)
    tasks = {}
    for g, root in enumerate(roots):
        for k, (src, questions, oracle) in enumerate(records(root)):
            family = (g, k if not g else profile(src)[0])
            for i, task in enumerate(questions):
                tasks[f"{g}-{4*k+i}"] = family, task, oracle, len(src.splitlines())
    result, ids = {}, set()
    seal = sha256()
    for model, budget in BUDGET.items():
        api = adapter(model)
        require(len(cases)*api.tariff.reservation <= budget, "ceiling")
        arms = {arm: {} for arm in DISTINCT}
        for i, case in enumerate(cases):
            key, arm, _ = case
            path = folder / f"{model}-{i}"
            run = execute(path, [case], api, api.tariff.reservation, "audit")
            row, = run["records"]
            require(row["response_id"] not in ids and key not in arms[arm], "duplicate")
            ids.add(row["response_id"])
            seal.update(sha256((path/"ledger.sqlite").read_bytes()).digest())
            family, task, oracle, lines = tasks[key]
            raw = row["raw"].encode() if row["status"] == "response" else None
            score = grade(task, oracle, raw, lines)
            array, distinct = diagnostic(task, oracle, raw, score["status"])
            arms[arm][key] = dict(row, family=family, transport=row["status"],
                                  null_array=array, distinct_finals=distinct, **score)
        require(all(a.keys() == tasks.keys() for a in arms.values()), "coverage")
        result[model] = {}
        for label, prefix in (("7E", "0-"), ("H", "1-"), ("all", "")):
            subset = {arm: {k: v for k, v in rows.items() if k.startswith(prefix)}
                      for arm, rows in arms.items()}
            result[model][label] = {a: paired(rows, subset["R0"]) for a, rows in subset.items()}
    return dict(ledger_sha256=seal.hexdigest(), models=result)


if __name__ == "__main__":
    old, new, ledger = map(Path, sys.argv[1:])
    print(json.dumps(report((old, new), ledger), sort_keys=True, indent=2))
