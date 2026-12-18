"""Offline-only route pilot. Emit a single verified input, or score separately."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.check_routes import read
from scripts.paired_cpu import load
from scripts.route_cases import CASES
from scripts.route_cost import contexts, prompt

MODES = ("R0", "R1", "R1b", "R1c", "R2", "R3", "R4", "R2p", "R3p", "R4p")


def trials(query, files, doc, items, row, offset):
    buffers, _ = contexts(files, doc, items, query)
    require(set(buffers) == set(row["prices"]) == set(MODES)
            and list(query) == row["query"], "pilot drift")
    for mode in MODES[offset:]+MODES[:offset]:
        msg = prompt(query, mode, buffers[mode])
        cost = row["prices"][mode]
        require(sha256(msg).hexdigest() == cost["sha256"] and len(msg) == cost["bytes"],
                "message identity")
        yield mode, msg


def plan(reports, roots, emit=None):
    rows = json.loads((reports/"rq-o8-views/route-cost.json").read_bytes())
    schedule = []
    for stem, cases in CASES.items():
        if emit and emit[0] not in cases:
            continue
        doc, files = load(stem, reports, roots[stem])
        items = read(reports, stem)["items"]
        for key, query in cases.items():
            if emit and emit[0] != key:
                continue
            row = rows[key]
            offset = len(schedule)//len(MODES)
            for mode, msg in trials(query, files, doc, items, row, offset):
                if emit:
                    if emit[1] == mode:
                        return msg
                    continue
                cost = row["prices"][mode]
                schedule.append(dict(case=key, mode=mode, sha256=cost["sha256"],
                                     fits=cost["fits"], tokens=cost["tokens"],
                                     missing_anchor=not all(cost.get("anchors", [True]))))
    require(not emit and len(schedule) == len({(r["case"], r["mode"]) for r in schedule}) == 60,
            "pilot population")
    return schedule


def grade(case, raw):
    from scripts.route_answers import ANSWERS
    from scripts.score_ports import score

    labels = score(raw, ANSWERS[case])
    return dict(steps=labels, exact=all(label == "correct" for label in labels))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("rv", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--emit", nargs=2, metavar=("CASE", "MODE"))
    action.add_argument("--score", metavar="CASE")
    action.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.score:
        print(json.dumps(grade(args.score, sys.stdin.read())))
        return
    result = plan(args.reports, {"cv32e40p": args.core, "cva6-rv64": args.rv}, args.emit)
    if args.emit:
        sys.stdout.buffer.write(result)
    else:
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
