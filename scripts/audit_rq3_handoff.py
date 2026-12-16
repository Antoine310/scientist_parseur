"""Reconcile a portable rehearsal with archived 7K packets and local MCP snapshots."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import expected
from scripts.oracle_evidence_representation import parse_json
from scripts.run_rq3_dry import snapshot

PIN = "9d9090930ba9181038644326eff5d0bb8dc9c9c1957554d1dc8cc9c784d7547d"


def canonical(value) -> bytes:
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=True).encode()


def event(call: dict, reply: dict) -> dict:
    data = canonical(reply)
    return dict(call=sha256(canonical({"call": call})).hexdigest(),
                response=sha256(data).hexdigest(), response_bytes=len(data))


def reconcile(plan: dict, answers: dict, rows: list) -> dict:
    totals = dict(messages=0, exchanges=0, message_bytes=0, response_bytes=0)
    require(len(rows) == 4 * len(plan), "population")
    remaining = {(key, arm) for key in plan for arm in "ABCD"}
    for row in rows:
        key, arm = row["case"], row["arm"]
        require((key, arm) in remaining, "duplicate or unknown")
        remaining.remove((key, arm))
        payload = plan[key]["arms"][arm]
        data = canonical(payload)
        events = []
        if arm == "D":
            replies = answers[key]
            require(len(payload["allowed_calls"]) == len(replies) == 3, "D scope")
            events = [event(call, reply) for call, reply in zip(payload["allowed_calls"], replies)]
        wanted = dict(case=key, arm=arm, status="receipt", message_bytes=len(data),
                      message=sha256(data).hexdigest(), events=events)
        require(canonical(row) == canonical(wanted), "transport mismatch")
        totals["messages"] += 1
        totals["message_bytes"] += len(data)
        totals["exchanges"] += len(events)
        totals["response_bytes"] += sum(e["response_bytes"] for e in events)
    return totals


def audit(conditions: Path, packets: Path, report: Path) -> dict:
    raw = packets.read_bytes()
    require(sha256(raw).hexdigest() == PIN, "7K packet file")
    plan = parse_json(raw)["packets"]
    observed = parse_json(report.read_bytes())
    rows = observed.pop("rows")
    def fingerprint(name):
        return sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()

    header = dict(schema="rq3_handoff_v1", inference=False, model_qualified=False,
                  transport_passed=True, acquisition_calls=12, probe=fingerprint("rq3_handoff_probe.py"),
                  filter=fingerprint("rq3_probe.py"))
    require(canonical(observed) == canonical(header), "invalid report header")
    answers = {}
    with TemporaryDirectory() as tmp:
        snapshot(conditions, Path(tmp))
        for folder in Path(tmp).iterdir():
            inputs = expected(folder)
            for q in "ABCD":
                answers[folder.name+"-"+q] = parse_json(inputs[q, "C"][0])["mcp"]
    return reconcile(plan, answers, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("conditions", "packets", "report"):
        parser.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), sort_keys=True))
