"""Read-only export of H28a. No credentials, dispatch, grading edits or provider identifiers."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

from rtlprep.native_ledger import require
from scripts.h28_accounting import reconcile
from scripts.h28a_ledger import MANIFEST, MODEL, RATE, protocol, run
from scripts.oracle_evidence_representation import parse_json


def sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def public_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def bind(root: Path, item: dict, body: bytes, raw: bytes) -> dict:
    """Check all settings independently of the request builder and the ledger's read path."""
    request = parse_json(body)
    tag = {"h28_trial": item["slot"]}
    msg = (root/"messages"/(item["sha256"]+".txt")).read_bytes()
    require(sha(body) == item["request_sha256"] and sha(msg) == item["sha256"]
            and request == dict(input=msg.decode(), model="gpt-6.1-terra", max_output_tokens=2048,
                                tools=[], tool_choice="none", store=False, truncation="disabled",
                                stream=False, background=False, service_tier="default",
                                prompt_cache_options={"mode": "explicit"}, reasoning={"effort": "medium"},
                                metadata=tag), "submitted body")
    obj = parse_json(raw)
    require(obj["metadata"] == tag and obj["reasoning"]["effort"] == "medium"
            and obj["model"] == request["model"] and obj["service_tier"] == "default"
            and obj["max_output_tokens"] == 2048 and obj["store"] is False
            and obj["tools"] == [] and obj["truncation"] == "disabled"
            and obj.get("previous_response_id") is None, "foreign response")
    usage = obj["usage"]
    inputs, outputs = usage["input_tokens"], usage["output_tokens"]
    cache = usage["input_tokens_details"]
    require(inputs == item["input_tokens"] and 0 < inputs <= 32768 and 0 <= outputs <= 2048
            and inputs+outputs == usage["total_tokens"] and cache["cached_tokens"] == 0
            and cache.get("cache_write_tokens", 0) in (0, None), "meter mismatch")
    return dict(cost_nusd=1000*inputs+5000*outputs, total_tokens=inputs+outputs)


def snapshot(root: Path, campaign: Path, *, partial=False):
    """A running campaign may have one durably reserved slot with no receipt yet."""
    manifest = parse_json((root/"manifest.json").read_bytes())
    dbfile = campaign/"ledger.sqlite"
    require(dbfile.is_file() and not dbfile.is_symlink(), "private ledger")
    plan = protocol()
    with closing(sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        (profile, reserved), = db.execute("SELECT profile,reserved FROM campaign")
        require(parse_json(profile)["simulated"] is False, "simulated ledger")
        rows = db.execute("SELECT pos,request,receipt,elapsed,seal FROM trials ORDER BY pos").fetchall()
    require(len(rows) == reserved <= 136, "reservation count")
    if partial and rows and rows[-1][2] is None:
        rows.pop()
    require(partial or len(rows) == 136, "incomplete campaign")
    records, checks = [], []
    for i, (pos, body, raw, elapsed, seal) in enumerate(rows):
        item = plan["items"][i]
        require(pos == i and raw is not None, "missing receipt")
        require(sha(json.dumps([item["slot"], sha(body), sha(raw), elapsed],
                               separators=(",", ":")).encode()) == seal, "changed receipt")
        checks.append(bind(root, item, body, raw))
        records.append(dict(slot=item["slot"], sha256=item["sha256"], elapsed_ns=elapsed, response=raw))
    report = reconcile(manifest, MANIFEST, MODEL, RATE, records)
    answers, usage = {}, []
    for rec, expected in zip(report["receipts"], checks, strict=True):
        require(all(rec[k] == v for k, v in expected.items()), "independent total")
        pin = rec["response_sha256"]
        require(pin not in answers, "response collision")
        answers[pin] = dict(case=rec["case"], text=rec["raw"], status=rec["status"])
        usage.append({k: rec[k] for k in ("slot", "response_sha256", "elapsed_ns", "input_tokens",
                                         "output_tokens", "cached_tokens", "reasoning_tokens",
                                         "total_tokens", "cost_nusd")})
    if not partial:
        actual = run(root, campaign, "audit", simulated=False)
        require(not actual["pending"] and actual["spent_nusd"] == sum(r["cost_nusd"] for r in checks)
                <= plan["reservation_nusd"] <= 2_000_000_000, "independent reconciliation")
    return answers, usage


def export(root: Path, campaign: Path, target: Path):
    answers, usage = snapshot(root, campaign)
    target.mkdir(mode=0o700)
    for name, payload in (("answers", answers), ("usage", usage)):
        raw = public_bytes(payload)
        with (target/(name+".json")).open("xb") as f:
            f.write(raw)
        print(name, len(payload), sha(raw))


if __name__ == "__main__":
    export(*(Path(s).resolve() for s in sys.argv[1:]))
