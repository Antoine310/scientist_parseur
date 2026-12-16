"""One public 7P triplet per model. Keep private HTTP envelopes off GitHub."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
from zipfile import ZipFile

from rtlprep.native_ledger import require
from scripts.rq3_standard import Standard, audit, live, ordered, quote
from scripts.score_rq3_pilot import references

ARCHIVES = {
    "conditions": ("17019296871", "f30c0e65012f813a0f4d7abaec50823b6725380e2498aa05b5c5a37c4807929c"),
    "pilot": ("17019451528", "6f661e25d407a463c178953162f261c3ab65d8de5110b4d901083f5777706a79"),
}
LIMITS = {"gpt-6.2-sol": 73728000, "gpt-6.1-terra": 36864000}


def prepare() -> None:
    for folder, (number, expected) in ARCHIVES.items():
        path = Path(number + ".zip")
        require(sha256(path.read_bytes()).hexdigest() == expected, "archive drift")
        Path(folder).mkdir()
        with ZipFile(path) as archive:
            archive.extractall(folder)
    references(Path("pilot"))
    trials()


def trials() -> list:
    require(sum(LIMITS.values()) == 110592000 and
            all(quote(m)["pilot"] == cap for m, cap in LIMITS.items()), "price drift")
    rows = ordered(Path("conditions"))
    require([(k, a) for k, a, _ in rows[:3]] == [("w4-0-B", a) for a in "ABC"], "triplet")
    return rows


def pilot() -> None:
    block = trials()
    with Path("pilot-start.json").open("x") as stream:
        json.dump(dict(run=os.environ["GITHUB_RUN_ID"], sha=os.environ["GITHUB_SHA"],
                       archives=ARCHIVES, bounds_nusd=LIMITS), stream)
    for model, cap in LIMITS.items():
        result = live(block, model, Path(model), "pilot", cap)
        require(result["received"] == 3, "partial pilot")


def export() -> None:
    public = Path("public-results")
    public.mkdir()
    complete = True
    block = trials()
    for model in LIMITS:
        folder = Path(model)
        path = folder / "ledger.sqlite"
        if not path.exists():
            complete = False
            continue
        provider = Standard(model, simulated=False)
        # Keep valid earlier observations even if a later request was interrupted.
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            rows = db.execute("SELECT pos,receipt,elapsed FROM trials ORDER BY pos").fetchall()
        for pos, raw, elapsed in rows:
            case, arm, msg = block[pos]
            record = dict(case=case, arm=arm, message=msg["id"], status="unverified")
            if raw is not None:
                record["receipt_sha256"] = sha256(raw).hexdigest()
                item = provider.parse(raw)
                del item["response_id"]
                record.update(item, elapsed_ns=elapsed)
            (public / f"{model}-{pos}.json").write_text(json.dumps(record, sort_keys=True))
        report = audit(block, Path("pilot"), folder, model, False)
        (public / f"{model}.json").write_text(json.dumps(report, sort_keys=True))
        complete &= report["received"] == 3
    require(complete, "incomplete pilot")


if __name__ == "__main__":
    commands = {"prepare": prepare, "pilot": pilot, "export": export}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=commands)
    args = parser.parse_args()
    commands[args.phase]()
