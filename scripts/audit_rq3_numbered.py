"""Reconcile 7J packets and score the three public arms without any generation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from rtlprep.native_ledger import require
from scripts.run_rq3_numbered import completed, prepare
from scripts.score_rq3_pilot import grade, references, summarize

ARMS = "ANP"


def evaluate(records: dict, refs: dict) -> dict:
    require(set(records) == {f"{v}-{q}-{arm}" for v, q in refs for arm in ARMS}, "trial set")
    rows = []
    ids = set()
    for (v, q), ref in refs.items():
        for arm in ARMS:
            key = f"{v}-{q}-{arm}"
            record = records[key]
            response = record["response"]
            require(response["id"] not in ids, "duplicate response")
            ids.add(response["id"])
            choice, = response["choices"]
            require(choice["finish_reason"] in ("stop", "length"), "finish")
            result = (grade(choice["message"]["content"], ref) if choice["finish_reason"] == "stop"
                      else dict(status="budget_exceeded"))
            rows.append(dict(key=key, condition=arm, requires_abstention=ref["value"] is None,
                             input_tokens=record["token_count"], latency_ns=record["latency_ns"],
                             output_tokens=response["usage"]["completion_tokens"], **result))
    conditions = {}
    for arm in ARMS:
        group = [r for r in rows if r["condition"] == arm]
        counts = summarize(group)
        counts["resources"] = {k: sum(r[k] for r in group)
                               for k in ("input_tokens", "output_tokens", "latency_ns")}
        counts["resources"]["median_latency_ns"] = median(r["latency_ns"] for r in group)
        counts["outside_file"] = sum(bool(r.get("nonexistent_lines")) for r in group)
        counts["abstained_on_unknown"] = sum(r["requires_abstention"] and r.get("abstained", False)
                                              for r in group)
        conditions[arm] = counts
    pairs = {}
    for first, last in ("AN", "NP"):
        pairs[first+last] = {}
        for metric in ("joint", "answer_exact", "justification_exact", "citations_exact"):
            # Count observed successes over the planned denominator, retaining failure statuses above.
            matched = Counter()
            for start in range(0, len(rows), 3):
                matched["".join(r["condition"] for r in rows[start:start+3]
                                if r["condition"] in (first, last) and r.get(metric)) or "none"] += 1
            pairs[first+last][metric] = dict(matched)
    return dict(schema="rq3_numbered_scores_v1", historical="A", rows=rows,
                conditions=conditions, paired=pairs)


def audit(previous: Path, conditions: Path, oracle: Path, output: Path) -> dict:
    controls, bodies = prepare(previous, conditions)
    records = completed(output, bodies)
    return evaluate({**controls, **records}, references(oracle))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "conditions", "oracle", "output"):
        parser.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, sort_keys=True))
