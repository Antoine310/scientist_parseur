"""Offline-only identities, capacity planning and reconciliation. No transport or API key."""
from hashlib import sha256

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h28_oracle import review
from scripts.rq3_responses import Tariff, decode, natural


def slots(manifest, pin):
    """The same message may occur several times. A trial has its own identity."""
    require(sha256(encode(manifest)).hexdigest() == pin, "unverified plan")
    result = {}
    for idx, item in enumerate(manifest["schedule"]):
        key = sha256(encode([pin, item])).hexdigest()
        require(key not in result, "duplicate trial")
        result[key] = dict(item, position=idx)
    return result


def estimate(manifest, pin, tariff: Tariff, overhead, window):
    """Advisory cl100k approximation and separate worst-case cap. Never authorizes a run."""
    natural(overhead, "invalid request overhead")
    natural(window, "invalid window")
    plan = slots(manifest, pin)
    inputs = []
    for item in plan.values():
        cell = manifest["cases"][item["case"]]["arms"][item["arm"]]
        inputs.append(cell["input_tokens"]+overhead)
    require(max(inputs) <= tariff.input_cap and tariff.input_cap+tariff.output_cap <= window,
            "insufficient input or output space")
    return dict(calls=len(inputs), estimated_input=sum(inputs), input_max=max(inputs),
                output_cap_total=len(inputs)*tariff.output_cap,
                reservation_nusd=len(inputs)*tariff.reservation, authorized=False)


def reconcile(manifest, pin, model, tariff: Tariff, records):
    """Review raw Responses receipts in their original order, including interrupted campaigns."""
    plan = slots(manifest, pin)
    require(len(records) <= len(plan), "extra receipt")
    seen, lines = set(), []
    for (key, trial), item in zip(plan.items(), records):
        require(item["slot"] == key and item["sha256"] == trial["sha256"], "crossed receipt")
        elapsed = natural(item["elapsed_ns"], "elapsed")
        raw = item["response"]
        require(type(raw) is bytes, "raw receipt required")
        row = decode(raw, model, tariff)
        require(row["response_id"] not in seen, "response replay")
        seen.add(row["response_id"])
        outcome = review(trial["case"], row["raw"].encode()) if row["status"] == "response" else None
        lines.append(dict(trial, slot=key, elapsed_ns=elapsed, response_sha256=sha256(raw).hexdigest(),
                          grading=outcome, total_tokens=row["input_tokens"]+row["output_tokens"], **row))
    totals = {k: sum(row[k] for row in lines) for k in
              ("input_tokens", "output_tokens", "total_tokens", "cost_nusd", "elapsed_ns")}
    for k in ("cached_tokens", "reasoning_tokens"):
        totals[k] = sum(row[k] for row in lines) if lines and all(row[k] is not None for row in lines) else None
    return dict(observed_only=totals, missing=len(plan)-len(lines), receipts=lines,
                scientific_verdict=None)
