"""Recount the public H28a answers, fixed grading and paired costs. No provider or private data."""
from collections import Counter
import json
import re
from statistics import median

from rtlprep.native_ledger import require
from scripts.h28_oracle import answers, review
from scripts.h28a_ledger import HOME, protocol, sha
from scripts.oracle_evidence_representation import parse_json


PINS = {
    "answers": "7cfabf85ccb9405d662eb9f498c394f5cf7e04af65a5806f8ffa81eb12e9a3be",
    "usage": "3bd7bda6024c472cf7a4f231b5f8c25b16b3d84a9193ca1b1c98eb310f3cd59d",
    "review": "2cbc44ed0b87faa8681f1fe194f84863611f67b720ab52c34d7199b510587595",
}
GROUPS = {
    "pilot": [f+n for f in ("mux", "order", "state", "wild") for n in "01"],
    "cpu": ["core/cva6.sv", "core/ex_stage.sv", "core/multiplier.sv"],
    "lsu": ["lsu0", "lsu1", "lsu2"],
    "sram": ["sram0", "sram1", "sram2"],
}


def read(name):
    raw = (HOME/(name+".json")).read_bytes()
    require(sha(raw) == PINS[name], "public data drift")
    return parse_json(raw)


def assess(case, reply, opinion):
    require(reply["case"] == case and type(reply["text"]) is str
            and reply["status"] in ("response", "service_refusal", "budget_exceeded"), "response")
    label = opinion["verdict"]
    require(label in ("ok", "partial", "error", "missing") and type(opinion["note"]) is str
            and (label == "ok" or opinion["note"].strip()), "review record")
    graded = review(case, reply["text"].encode()) if reply["status"] == "response" else {}
    parsed = graded.get("status", "invalid") != "invalid"
    match = graded.get("status") == "review"
    require(parsed or label != "ok", "cannot validate an unparsed answer")
    values, alt = graded.get("values", False), graded.get("alternative", False)
    return dict(parsed=parsed, primary=values, alternative=alt, all_values=values and alt,
                citations=graded.get("citations", False), extra=graded.get("extra", []),
                exact=match, explanation=label, joint=match and label == "ok",
                conditional=case in ("lsu2", "sram2"))


def records(plan, costs, replies, opinions):
    names = {case: group for group, tasks in GROUPS.items() for case in tasks}
    require(len(names) == 17 and names.keys() == answers().keys(), "strata")
    require(len(plan["items"]) == len(costs) == len(replies) == 136 and replies.keys() == opinions.keys(),
            "public population")
    seen, grid = set(), {}
    for trial, cost in zip(plan["items"], costs, strict=True):
        case, arm, passage = trial["case"], trial["arm"], trial["passage"]
        pos = (case, arm, passage)
        pin = cost["response_sha256"]
        require(cost["slot"] == trial["slot"] and pin not in seen and pos not in grid
                and re.fullmatch("[0-9a-f]{64}", pin) and pin in replies, "response mapping")
        seen.add(pin)
        n, m = cost["input_tokens"], cost["output_tokens"]
        require(all(type(cost[k]) is int and cost[k] >= 0 for k in (
            "input_tokens", "output_tokens", "elapsed_ns", "total_tokens", "cost_nusd", "cached_tokens"))
            and cost["elapsed_ns"] > 0 and n == trial["input_tokens"] and m <= 2048
            and n+m == cost["total_tokens"] and cost["cached_tokens"] == 0
            and n*1000+m*5000 == cost["cost_nusd"], "cost or token drift")
        reasoning = cost["reasoning_tokens"]
        require(reasoning is None or type(reasoning) is int and 0 <= reasoning <= m, "reasoning subset")
        row = assess(case, replies[pin], opinions[pin])
        grid[pos] = dict(row, group=names[case], case=case, arm=arm, passage=passage,
                         status=replies[pin]["status"], **cost)
    require(sum(c["cost_nusd"] for c in grid.values()) <= plan["reservation_nusd"] <= 2_000_000_000,
            "ceiling")
    return grid


def counts(rows):
    out = {k: sum(row[k] for row in rows) for k in (
        "input_tokens", "output_tokens", "cached_tokens", "total_tokens", "cost_nusd", "elapsed_ns",
        "parsed", "primary", "alternative", "all_values", "citations", "exact", "joint")}
    optional = [row["reasoning_tokens"] for row in rows]
    return dict(out, n=len(rows), status=dict(Counter(r["status"] for r in rows)),
                reasons=dict(Counter(r["explanation"] for r in rows)),
                extra=sum(bool(r["extra"]) for r in rows),
                reasoning_tokens=sum(optional) if None not in optional else None,
                median_ms=round(median(r["elapsed_ns"] for r in rows)/1e6, 3))


def compare(grid, cases, base, candidate, field):
    paired = Counter()
    wins, losses = [], []
    for case in cases:
        for i in (1, 2):
            left, right = grid[case, base, i], grid[case, candidate, i]
            delta = int(right[field])-int(left[field])
            paired[{0: "tie", 1: "win", -1: "loss"}[delta]] += 1
            if delta:
                (wins if delta > 0 else losses).append([case, i])
    return dict(win=wins, loss=losses, tie=paired["tie"])


def report(grid):
    panels = {}
    for group, cases in GROUPS.items():
        arms = "ABRF" if group in ("pilot", "cpu") else "ABPQ"
        totals, pairs = {}, {}
        for arm in arms:
            rows = [grid[c, arm, i] for c in cases for i in (1, 2)]
            totals[arm] = dict(counts(rows),
                               twice=sum(all(grid[c, arm, i]["joint"] for i in (1, 2)) for c in cases),
                               once=sum(grid[c, arm, 1]["joint"] != grid[c, arm, 2]["joint"] for c in cases))
        for ref, target in (("A", "B"), ("A", arms[2]), ("A", arms[3]), ("B", arms[2]),
                            ("B", arms[3]), (arms[2], arms[3])):
            pairs[ref+target] = {k: compare(grid, cases, ref, target, k) for k in ("exact", "joint")}
        panels[group] = dict(arms=totals, pairs=pairs)
    conditional = [row for row in grid.values() if row["conditional"]]
    require(len(conditional) == 16, "conditional count")
    return dict(totals=counts(list(grid.values())), conditional=counts(conditional), panels=panels)


def load():
    return records(protocol(), read("usage"), read("answers"), read("review"))


if __name__ == "__main__":
    print(json.dumps(report(load()), ensure_ascii=False, indent=2, sort_keys=True))
