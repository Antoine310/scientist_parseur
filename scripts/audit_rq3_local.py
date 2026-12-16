"""Offline audit of the fixed local 7G run. Never start a model."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.audit_rq3_dry import expected
from scripts.oracle_evidence_representation import parse_json
from scripts.run_rq3_local import (CAP, RUNTIME, calibration_plan, controls, metadata,
                                   pilot_body, validate)
from scripts.score_rq3_pilot import evaluate


def plan():
    return [f"w{w}-{suffix}-{q}-{arm}" for w in (4, 8) for suffix in (0, 1)
            for q in "ABCD" for arm in "BCA"]


def read(path: Path):
    return parse_json(path.read_bytes())


def check_record(record: dict, body: dict, cap: int) -> dict:
    choice = validate(record, body, cap)
    response = record["response"]
    timings, usage = response["timings"], response["usage"]
    require(response["system_fingerprint"] == RUNTIME and timings["cache_n"] == 0,
            "server version or reused cache")
    require(timings["predicted_n"] == usage["completion_tokens"]
            and timings["prompt_n"] == usage["prompt_tokens"], "server counters")
    require(choice["message"]["role"] == "assistant" and isinstance(choice["message"]["content"], str),
            "assistant completion")
    require(all(type(record[k]) is int and record[k] > 0 for k in ("startup_ns", "latency_ns")), "durations")
    return choice


def collect(run: Path, conditions: Path) -> dict:
    """Bind the unmodified measurement records to independently reconstructed requests."""
    spec, requests = calibration_plan()
    meta = read(run/"meta.json")
    require(meta == metadata(), "configuration mismatch")
    controls_raw = {}
    for key, body in requests.items():
        require((run/key/"request.json").read_bytes() == encode(body), "control payload")
        record = read(run/key/"response.json")
        check_record(record, body, spec["input_token_cap"])
        controls_raw[key] = record
    recalculated = controls.summarize(spec, {k: v["response"] for k, v in controls_raw.items()})
    require(recalculated["qualified"] and recalculated == read(run/"calibration.json"), "qualification")
    folder = run/"pilot"
    require({p.name for p in folder.iterdir()} == set(plan()) | {"acquisitions.json"}, "pilot cases")
    records = []
    inputs = {p.name: expected(p) for p in conditions.iterdir()}
    for key in plan():
        variant, q, arm = key.rsplit("-", 2)
        payload, source = inputs[variant][q, arm]
        body = pilot_body(payload)
        require((folder/key/"request.json").read_bytes() == encode(body), "pilot payload")
        record = read(folder/key/"response.json")
        check_record(record, body, CAP)
        records.append(dict(key=key, source_sha256=source, measurement=record))
    return dict(schema="rq3_local_raw_v1", meta=meta, controls=controls_raw,
                acquisitions=read(folder/"acquisitions.json"), pilot=records)


def score(data: dict, oracle: Path) -> dict:
    require(data["schema"] == "rq3_local_raw_v1" and data["meta"] == metadata(), "run profile")
    require([entry["key"] for entry in data["pilot"]] == plan(), "paired order")
    journal = []
    for trial in data["pilot"]:
        variant, q, arm = trial["key"].rsplit("-", 2)
        choice, = trial["measurement"]["response"]["choices"]
        # A truncated prefix must never count as a valid answer, even if parseable.
        truncated = choice["finish_reason"] == "length"
        require(truncated or choice["finish_reason"] == "stop", "unknown finish reason")
        journal.append(dict(variant=variant, question=q, condition=arm,
                            source_sha256=trial["source_sha256"],
                            status="budget_exceeded" if truncated else "response",
                            raw=None if truncated else choice["message"]["content"]))
    result = evaluate(oracle, encode(journal))
    for arm, counts in result["conditions"].items():
        entries = [item["measurement"] for item in data["pilot"] if item["key"].endswith("-"+arm)]
        usage = [e["response"]["usage"] for e in entries]
        counts["resources"] = dict(
            input_tokens=sum(r["prompt_tokens"] for r in usage),
            output_tokens=sum(r["completion_tokens"] for r in usage),
            median_latency_ns=median(e["latency_ns"] for e in entries),
            startup_ns=sum(e["startup_ns"] for e in entries),
            latency_ns=sum(e["latency_ns"] for e in entries))
    result["paired"] = {}
    for metric in ("joint", "answer_exact"):
        paired = Counter()
        for i in range(0, len(result["rows"]), 3):
            block = result["rows"][i:i+3]
            require("".join(row["condition"] for row in block) == "ABC", "scoring order")
            paired["".join(row["condition"] for row in block if row.get(metric)) or "none"] += 1
        result["paired"][metric] = dict(paired)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "conditions", "oracle"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(collect(args.run, args.conditions), args.oracle), sort_keys=True, indent=2))
