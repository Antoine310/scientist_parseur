"""Offline evaluator for the 7N fixture. No inference and no experimental model score."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.rq3_api import execute
from scripts.rq3_handoff import packets
from scripts.rq3_manual import SCHEMA, schedule, score
from scripts.rq3_responses import Fixture
from scripts.score_rq3_pilot import references


def summarize(records: list) -> dict:
    totals = Counter()
    for entry in records:
        for name in ("input_tokens", "output_tokens", "elapsed_ns", "cost_nusd"):
            totals[name] += entry[name]
    for name in ("cached_tokens", "reasoning_tokens"):
        values = [entry[name] for entry in records]
        totals[name] = None if None in values else sum(values)
    return dict(received=len(records), **totals)


def evaluate(trials: list, refs: dict, report: dict) -> dict:
    records = report["records"]
    require(report["manifest"]["provider"] == Fixture.name and
            report["manifest"]["model"] == Fixture.model, "fixture only")
    for record in records:
        require((record["input_tokens"], record["cached_tokens"], record["output_tokens"],
                 record["reasoning_tokens"], record["cost_nusd"]) ==
                (1000, 200, 100, 40, 1250000), "fixture oracle")
    require(report["spent_nusd"] == 1250000*len(records), "fixture total")
    journal = dict(schema=SCHEMA, model=Fixture.model,
                   entries=[dict(id=r["message"], status=r["status"], raw=r["raw"]) for r in records])
    grades = score(trials, refs, journal)
    require(all(row["status"] in ("missing", "invalid_schema") for row in grades["rows"]),
            "fixture must never count as a valid answer")
    arms = {}
    for arm in "ABC":
        group = [r for r in records if r["arm"] == arm]
        arms[arm] = dict(resources=summarize(group), statuses=grades["conditions"][arm]["statuses"])
    return dict(simulated=True, inference=False, state=report["state"], conditions=arms,
                totals=summarize(records), planned=len(trials), unsent=report["unsent"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("conditions", "oracle", "campaign"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--budget-nusd", type=int, required=True)
    args = parser.parse_args()
    trials = schedule(packets(args.conditions))
    report = execute(args.campaign, trials, Fixture(), args.budget_nusd, "audit")
    print(json.dumps(evaluate(trials, references(args.oracle), report), indent=2, sort_keys=True))
