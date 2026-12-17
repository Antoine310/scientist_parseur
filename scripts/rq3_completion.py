"""Public 7Q. Link the exported pilot to new, disjoint ledgers."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from zipfile import ZipFile

from rtlprep.native_ledger import require
from scripts.audit_rq3_api import summarize
from scripts.rq3_api import execute
from scripts.rq3_dispatch import LIMITS, prepare, trials
from scripts.rq3_manual import SCHEMA, score
from scripts.rq3_standard import Standard, openai
from scripts.score_rq3_pilot import references

PILOT = "106ac99867455fad17dbe081373bd97800e935af1254686b0567b304ff2a08de"
MODE = "complete-1880064000-nUSD"
PUBLIC = Path("measurements")
MODELS = tuple(LIMITS)


def history(runs: list, current: int, sha: str) -> None:
    paid = [r for r in runs if r["display_title"] != "RQ3-7Q-check"]
    require(len(paid) == 1, "unexpected dispatch history")
    r = paid[0]
    require(r["display_title"] == "RQ3-7Q-"+MODE and r["id"] == current and
            r["head_sha"] == sha and r["head_branch"] == "main" and
            r["event"] == "workflow_dispatch" and r["run_attempt"] == 1 and
            r["actor"]["login"] == "Antoine310", "dispatch drift")


def schedule(block: list) -> dict:
    require(len(block) == len({row[2]["id"] for row in block}) == 48, "population")
    require([(k, a) for k, a, _ in block[:3]] == [("w4-0-B", a) for a in "ABC"], "pilot")
    groups = {"main": block[3:], "BCA": [block[i] for i in (1, 2, 0)],
              "CAB": [block[i] for i in (2, 0, 1)]}
    return {(phase, model): rows for phase, rows in groups.items() for model in MODELS}


def prior(block: list) -> dict:
    path = Path("17064652220.zip")
    require(sha256(path.read_bytes()).hexdigest() == PILOT, "pilot archive drift")
    with ZipFile(path) as z:
        records = {m: [json.loads(z.read(f"public-results/{m}-{i}.json"))
                       for i in range(3)] for m in MODELS}
    for model, rows in records.items():
        for rec, (case, arm, msg) in zip(rows, block[:3], strict=True):
            require((rec["case"], rec["arm"], rec["message"]) == (case, arm, msg["id"]),
                    "pilot mismatch")
    require(sum(r["cost_nusd"] for rows in records.values() for r in rows) == 11330000,
            "pilot cost")
    return records


def reservations(groups: dict) -> dict:
    caps = {k: len(v)*Standard(k[1], simulated=False).tariff.reservation
            for k, v in groups.items()}
    require(sum(caps.values()) == 1880064000 and
            sum(caps.values())+11330000+24576000 <= 2000000000, "budget drift")
    return caps


def save(name: str, data: dict) -> None:
    with (PUBLIC / (name+".json")).open("x") as stream:
        json.dump(data, stream, sort_keys=True)


def collect(groups: dict, transport, *, simulated: bool) -> None:
    caps = reservations(groups)
    PUBLIC.mkdir()
    save("manifest", dict(pilot_sha256=PILOT, run=os.environ["GITHUB_RUN_ID"],
                          sha=os.environ["GITHUB_SHA"], simulated=simulated,
                          maximum_new_nusd=sum(caps.values())))
    for (phase, model), rows in groups.items():
        provider = Standard(model, transport, simulated=simulated)
        name = f"{phase}-{model}"
        for i, (_, _, msg) in enumerate(rows):
            # A missing matching result after reservation requires reconciliation.
            save(f"{name}-{i}-start", dict(message=msg["id"]))
            result = execute(Path(name), rows, provider, caps[phase, model],
                             "resume" if i else "start", limit=1)
            require(result["received"] == i+1, "unexpected receipt count")
            rec = result["records"][-1]
            del rec["response_id"]
            save(f"{name}-{i}", rec)


def grade(model: str, plan: list, records: list, refs: dict) -> dict:
    entries = []
    for (case, arm, msg), rec in zip(plan, records, strict=True):
        require((case, arm, msg["id"]) == (rec["case"], rec["arm"], rec["message"]),
                "record mismatch")
        entries.append(dict(id=rec["message"], status=rec["status"], raw=rec["raw"]))
    report = score(plan, refs, dict(schema=SCHEMA, model=model, entries=entries))
    for arm, group in report["conditions"].items():
        selected = [rec for rec in records if rec["arm"] == arm]
        group["resources"] = summarize(selected)
        group["generation_ns"] = sum(rec["generation_ns"] for rec in selected)
    return report


def evaluate(block: list, groups: dict, initial: dict, refs: dict) -> None:
    save("pilot-records", initial)
    for (phase, model), rows in groups.items():
        name = f"{phase}-{model}"
        records = [json.loads((PUBLIC / f"{name}-{i}.json").read_bytes())
                   for i in range(len(rows))]
        if phase == "main":
            rows = block
            records = initial[model] + records
        save(name+"-score", grade(model, rows, records, refs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("prepare", "collect", "score"))
    step = parser.parse_args().step
    if step == "prepare":
        prepare()
        if os.environ["MODE"] == MODE:
            history([json.loads(s) for s in Path("history.jsonl").read_text().splitlines()],
                    int(os.environ["GITHUB_RUN_ID"]), os.environ["GITHUB_SHA"])
    block = trials()
    initial = prior(block)
    groups = schedule(block)
    reservations(groups)
    if step == "collect":
        require(os.environ["MODE"] == MODE and os.environ.get("OPENAI_API_KEY"), "authorization")
        collect(groups, openai, simulated=False)
    if step == "score":
        evaluate(block, groups, initial, references(Path("pilot")))
