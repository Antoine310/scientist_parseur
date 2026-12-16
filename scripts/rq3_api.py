"""Public API rehearsal. The command line only instantiates the offline fixture."""
import argparse
from contextlib import closing
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3
from time import perf_counter_ns
from typing import Protocol

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact
from scripts.rq3_handoff import packets
from scripts.rq3_manual import schedule
from scripts.rq3_responses import Fixture, Tariff, natural
from scripts.run_rq3_dry import digest


class Provider(Protocol):
    name: str
    model: str
    tariff: Tariff

    def prepare(self, prompt: str) -> bytes: ...
    def send(self, body: bytes) -> bytes: ...
    def parse(self, raw: bytes) -> dict: ...


def plan(trials: list, provider: Provider, budget: int) -> tuple[dict, list]:
    natural(budget, "budget")
    bodies, slots = [], []
    for case, arm, item in trials:
        require(digest(item["text"].encode()) == item["id"], "message hash")
        body = provider.prepare(item["text"])
        bodies.append(body)
        slots.append(dict(case=case, arm=arm, message=item["id"], request=digest(body)))
    require(slots and len(set(bodies)) == len(slots), "duplicate request")
    reserve = provider.tariff.reservation
    return dict(schema="rq3_api_v1", provider=provider.name, model=provider.model,
                tariff=asdict(provider.tariff), budget_nusd=budget, reservation_nusd=reserve,
                worst_case_nusd=reserve*len(slots), slots=slots), bodies


def journal(path: Path, manifest: dict, mode: str) -> sqlite3.Connection:
    require(mode in ("start", "resume", "audit"), "mode")
    if mode == "start":
        path.mkdir(mode=0o700)
    require(path.is_dir() and not path.is_symlink(), "campaign directory")
    file = path/"ledger.sqlite"
    require(not file.is_symlink(), "linked ledger")
    access = {"start": "rwc", "resume": "rw", "audit": "ro"}[mode]
    db = sqlite3.connect(file.absolute().as_uri()+"?mode="+access, uri=True)
    try:
        db.execute("PRAGMA synchronous=FULL")
        if mode == "start":
            with db:
                db.execute("CREATE TABLE campaign(profile BLOB NOT NULL, reserved INTEGER NOT NULL)")
                db.execute("CREATE TABLE trials(pos INTEGER PRIMARY KEY, request BLOB NOT NULL,"
                           " receipt BLOB, elapsed INTEGER, seal TEXT)")
                db.execute("INSERT INTO campaign VALUES (?,0)", (compact(manifest),))
        return db
    except BaseException:
        db.close()
        raise


def read_prefix(db, manifest, bodies, provider):
    (profile, reserved), = db.execute("SELECT profile,reserved FROM campaign")
    require(profile == compact(manifest), "campaign drift")
    rows = db.execute("SELECT pos,request,receipt,elapsed,seal FROM trials ORDER BY pos").fetchall()
    require(len(rows) == reserved <= len(bodies), "reservation count")
    ids, records = set(), []
    spent = 0
    for i, (pos, body, raw, elapsed, seal) in enumerate(rows):
        require(pos == i and body == bodies[i], "request drift")
        require(raw is not None, "uncertain submission; stop for reconciliation")
        require(seal == fingerprint(body, raw, elapsed), "receipt drift")
        record = provider.parse(raw)
        require(record["response_id"] not in ids, "duplicate response")
        ids.add(record["response_id"])
        require(spent + manifest["reservation_nusd"] <= manifest["budget_nusd"], "reservation drift")
        require(natural(record["cost_nusd"], "cost") <= manifest["reservation_nusd"], "cost bound")
        spent += record["cost_nusd"]
        records.append(dict(record, elapsed_ns=elapsed, **manifest["slots"][i]))
    return records, spent


def fingerprint(body: bytes, raw: bytes, elapsed: int) -> str:
    return digest(compact([digest(body), digest(raw), natural(elapsed, "latency")]))


def execute(path: Path, trials: list, provider: Provider, budget: int,
            mode: str, limit: int | None = None) -> dict:
    manifest, bodies = plan(trials, provider, budget)
    if limit is not None:
        natural(limit, "limit")
    sent = 0
    with closing(journal(path, manifest, mode)) as db:
        while True:
            # One snapshot and at most one new reservation per transaction.
            with db:
                db.execute("BEGIN" if mode == "audit" else "BEGIN IMMEDIATE")
                records, spent = read_prefix(db, manifest, bodies, provider)
                i = len(records)
                if i == len(bodies):
                    state = "complete"
                elif spent + manifest["reservation_nusd"] > budget:
                    state = "budget_stop"
                elif mode == "audit" or sent == limit:
                    state = "partial"
                else:
                    db.execute("INSERT INTO trials(pos,request) VALUES (?,?)", (i, bodies[i]))
                    db.execute("UPDATE campaign SET reserved=reserved+1")
                    state = "reserved"
            if state != "reserved":
                break
            # A crash or transport exception leaves the durable reservation unresolved.
            start = perf_counter_ns()
            raw = provider.send(bodies[i])
            elapsed = perf_counter_ns()-start
            require(type(raw) is bytes, "response bytes")
            with db:
                changed = db.execute("UPDATE trials SET receipt=?,elapsed=?,seal=? "
                                     "WHERE pos=? AND receipt IS NULL",
                                     (raw, elapsed, fingerprint(bodies[i], raw, elapsed), i))
                require(changed.rowcount == 1, "reservation lost")
            sent += 1
    return dict(manifest=manifest, state=state, spent_nusd=spent, remaining_nusd=budget-spent,
                received=len(records), unsent=len(bodies)-len(records), records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    parser.add_argument("mode", choices=("estimate", "start", "resume", "audit"))
    parser.add_argument("--campaign", type=Path)
    parser.add_argument("--budget-nusd", required=True, type=int)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    provider = Fixture()
    trials = schedule(packets(args.conditions))
    if args.mode == "estimate":
        result, _ = plan(trials, provider, args.budget_nusd)
    else:
        require(args.campaign is not None, "missing campaign path")
        result = execute(args.campaign, trials, provider, args.budget_nusd, args.mode, args.limit)
    print(json.dumps(dict(simulated=True, inference=False, result=result), sort_keys=True, indent=2))
