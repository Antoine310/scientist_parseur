"""Public manual pilot. Keep the evaluator and answer key outside the operator page."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_handoff import frame, packets
from scripts.score_rq3_pilot import grade, references, summarize

SCHEMA = "rq3_manual_v1"
FAILURES = ("service_refusal", "budget_exceeded", "integration_error", "timeout")


def schedule(plan: dict) -> list:
    ordered = []
    for block in range(3):
        for i, key in enumerate(sorted(plan)):
            arm = "ABC"[(block + i) % 3]
            prompt = frame(plan[key]["arms"][arm])[:-1]
            ordered.append((key, arm, dict(id=sha256(prompt).hexdigest(), text=prompt.decode())))
    require(len({item["id"] for _, _, item in ordered}) == len(ordered) == 48, "manual population")
    return ordered


def render(trials: list) -> str:
    template = Path(__file__).with_name("rq3_manual.html").read_text()
    items = [item for _, _, item in trials]
    data = json.dumps(items, ensure_ascii=True).replace("<", "\\u003c")
    return template.replace("__TRIAL_DATA__", data)


def score(trials: list, refs: dict, log: dict) -> dict:
    require(type(log) is dict and set(log) == {"schema", "model", "entries"} and
            log["schema"] == SCHEMA, "journal header")
    require(type(log["model"]) is str and 0 < len(log["model"].strip()) <= 120, "model label")
    entries = log["entries"]
    require(type(entries) is list and len(entries) <= len(trials), "journal length")
    rows = []
    for i, (key, arm, item) in enumerate(trials):
        ref = refs[key.rsplit("-", 1)[0], key[-1]]
        result = dict(status="missing")
        if i < len(entries):
            entry = entries[i]
            require(type(entry) is dict and set(entry) == {"id", "status", "raw"}
                    and entry["id"] == item["id"], "wrong trial")
            status, raw = entry["status"], entry["raw"]
            require(type(raw) is str and len(raw) <= 65536, "response size")
            if status == "response":
                require(raw.strip(), "empty response")
                result = grade(raw, ref)
            else:
                require(status in FAILURES, "unknown status")
                result = dict(status=status)
            result["raw_sha256"] = sha256(raw.encode()).hexdigest()
        rows.append(dict(case=key, condition=arm, id=item["id"],
                         requires_abstention=ref["value"] is None, **result))
    return dict(schema="rq3_manual_score_v1", model_label=log["model"], verified_model=False,
                blind_qualified=False, received=len(entries), rows=rows,
                conditions={arm: summarize([r for r in rows if r["condition"] == arm]) for arm in "ABC"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--page", action="store_true")
    mode.add_argument("--text", type=Path, help="new directory for numbered text prompts")
    mode.add_argument("--score", type=Path, nargs=2, metavar=("ORACLE", "JOURNAL"))
    args = parser.parse_args()
    trials = schedule(packets(args.conditions))
    if args.text:
        args.text.mkdir(mode=0o700)
        for i, (_, _, item) in enumerate(trials, 1):
            (args.text/f"{i:02}.txt").write_bytes(item["text"].encode())
    elif args.page:
        print(render(trials))
    else:
        oracle, journal = args.score
        report = score(trials, references(oracle), parse_json(journal.read_bytes()))
        print(json.dumps(report, sort_keys=True, indent=2))
