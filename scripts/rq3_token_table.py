"""Reconcile exported 7Q counts with the six 7P observations. No inference."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from rtlprep.native_ledger import require
from scripts.rq3_completion import MODELS, PILOT
from scripts.rq3_responses import natural


def tokens(record):
    entry = natural(record["input_tokens"], "invalid input")
    output = natural(record["output_tokens"], "invalid output")
    reasoning = record["reasoning_tokens"]
    require(reasoning is None or natural(reasoning, "invalid reasoning") <= output, "reasoning")
    require(entry > 0 and record["arm"] in ("A", "B", "C"), "record")
    return entry, output, entry+output


def table(path: Path):
    groups = defaultdict(list)
    with ZipFile(path) as archive:
        require(len(archive.namelist()) == len(set(archive.namelist())), "duplicate file")

        def read(name):
            return json.loads(archive.read(name+".json"))

        meta = read("manifest")
        require(meta["simulated"] is False and meta["pilot_sha256"] == PILOT, "pilot")
        initial = read("pilot-records")
        for model in MODELS:
            for phase in ("main", "BCA", "CAB"):
                stem = f"{phase}-{model}"
                records = list(initial[model]) if phase == "main" else []
                for i in range(45 if phase == "main" else 3):
                    rec = read(f"{stem}-{i}")
                    require(rec["message"] == read(f"{stem}-{i}-start")["message"], "start")
                    records.append(rec)
                report = read(stem+"-score")
                require(report["model_label"] == model and len({r["message"] for r in records})
                        == len(records) == (48 if phase == "main" else 3), "population")
                for rec, row in zip(records, report["rows"], strict=True):
                    require((rec["arm"], rec["message"]) == (row["condition"], row["id"]), "slot")
                    groups[phase, model, rec["arm"]].append(tokens(rec))
                for arm in "ABC":
                    group = groups[phase, model, arm]
                    require(len(group) == (16 if phase == "main" else 1), "arm count")
                    counts = tuple(map(sum, zip(*group)))
                    costs = report["conditions"][arm]["resources"]
                    require(counts[:2] == (costs["input_tokens"], costs["output_tokens"]), "totals")
                    yield (phase, model, arm, len(group), *counts)


if __name__ == "__main__":
    rows = list(table(Path(sys.argv[1])))
    out = csv.writer(sys.stdout)
    out.writerow(("phase", "model", "arm", "responses", "input_tokens", "output_tokens", "total_tokens"))
    out.writerows(rows)
    out.writerow(("all", "all", "all", *map(sum, zip(*(r[3:] for r in rows)))))
