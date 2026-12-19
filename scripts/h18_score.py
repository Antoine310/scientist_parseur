"""Recompute H18 observations, including failed cases, without credentials or network."""
from collections import Counter
import json
import re
from statistics import median

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h13_score import citations, parse
from scripts.h18_replay import ARMS, HOME, MISSING, parse_json, protocol, targets

def amount(row: dict, n: int, spec: dict) -> int:
    fields = ("input_tokens", "output_tokens", "cached_tokens", "reasoning_tokens",
              "generation_ns", "cost_nusd")
    require(all(type(row[k]) is int and row[k] >= 0 for k in fields), "resource type")
    require(row["input_tokens"] == n and row["cached_tokens"] == 0 and row["generation_ns"] > 0
            and row["reasoning_tokens"] <= row["output_tokens"] <= spec["output_cap"], "usage")
    price = n*spec["input_nusd"] + row["output_tokens"]*spec["output_nusd"]
    require(price == row["cost_nusd"], "cost")
    return price


def score(rows: list) -> dict:
    spec, plan = protocol()
    keys = targets(spec)
    require(len(rows) == spec["generation_cap"], "incomplete panel")
    totals = {a: Counter() for a in ARMS}
    joint = {a: {} for a in ARMS}
    latencies = {a: [] for a in ARMS}
    spent = 0
    for row, item, n in zip(rows, plan["items"], spec["provider_counts"], strict=True):
        i, a = item["case"], item["view"]
        require(type(row["i"]) is int and (row["i"], row["arm"]) == (i, a), "trial order")
        require(re.fullmatch("[0-9a-f]{64}", row["raw_sha256"]) and
                row["status"] in ("response", "service_refusal", "budget_exceeded"), "response")
        spent += amount(row, n, spec)
        answer, grade = row["answer"], row["grade"]
        require(type(grade) is str and re.fullmatch("[CEU]{3}", grade), "content grade")
        if answer is None:
            require(grade == "UUU", "missing response")
        else:
            require(row["status"] == "response" and parse(encode(answer)) == answer,
                    "invalid answer")
            require(all(mark == "U" or value is not None
                        for mark, value in zip(grade, answer["facts"], strict=True)), "missing fact")
        locations = set.union(*keys[i]) - MISSING[a]
        refs = citations(answer, keys[i], locations)
        require(encode(row["evidence"]) == encode(refs), "direct citations")
        joint[a][i] = grade == "CCC" and all(refs)
        totals[a].update(grade)
        totals[a].update(citations=sum(refs), correct_cited=sum(
            hit and g == "C" for g, hit in zip(grade, refs, strict=True)),
            complete=int(grade == "CCC"), joint=int(joint[a][i]),
            input_tokens=n, output_tokens=row["output_tokens"],
            reasoning_tokens=row["reasoning_tokens"], total_tokens=n+row["output_tokens"],
            cost_nusd=row["cost_nusd"])
        latencies[a].append(row["generation_ns"])
    require(spent <= spec["reservation_nusd"] <= spec["budget_nusd"], "budget exceeded")
    for a, t in totals.items():
        for mark in "CEU":
            t.setdefault(mark, 0)
        t["contrast_joint"] = joint[a][2] and joint[a][3]
        t["median_ms"] = median(latencies[a])/1_000_000
    return dict(arms=totals, joint=joint, cost_nusd=spent,
                remaining_nusd=spec["budget_nusd"]-spent)


if __name__ == "__main__":
    print(json.dumps(score(parse_json((HOME/"results.json").read_bytes())), indent=2))
