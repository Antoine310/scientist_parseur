"""Private host only. Emit one raw trial or grade one response, never both."""
import argparse
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.h_receipt import audit
from scripts.h_score import grade
from scripts.h_verify import records
from scripts.verify_rq3_reserve import read_file, parse_json

FORMAT = ("Return only JSON with trace (decimal values after each rising edge, or null "
          "if indeterminate), witnesses (two possible initial states giving different final "
          "values when indeterminate, otherwise []), support (distinct physical line numbers).")


def render(instructions, rtl, task):
    stimulus = dict(initial=task["initial"], steps=[
        {key: step[key] for key in ("a", "b", "d")} for step in task["steps"]])
    lines = [f"{i} {line}" for i, line in enumerate(rtl.decode().splitlines(), 1)]
    return json.dumps(dict(instructions=instructions.decode(), format=FORMAT,
                           stimulus=stimulus, source=lines), sort_keys=True,
                      ensure_ascii=False, separators=(",", ":")).encode()


def dry_run(roots):
    totals = {}
    seen = set()
    for name, root in roots.items():
        instructions = read_file(root/"task.txt")
        counts = dict(messages=0, keys_accepted=0, missing=0, invalid=0)
        for rtl, tasks, oracle in records(root):
            size = len(rtl.decode().splitlines())
            for task in tasks:
                buf = render(instructions, rtl, task)
                obj = parse_json(buf)
                require(set(obj) == {"instructions", "format", "stimulus", "source"}
                        and obj["stimulus"] == {k: v for k, v in task.items() if k != "id"}
                        and task["id"].encode() not in buf and buf not in seen, "trial drift")
                require([line.partition(" ")[2] for line in obj["source"]] ==
                        rtl.decode().splitlines(), "line drift")
                seen.add(buf)
                counts["messages"] += 1
                raw = json.dumps(oracle["answers"][task["id"]]).encode()
                counts["keys_accepted"] += grade(task, oracle, raw, size)["exact"]
                for label, bad in (("missing", None), ("invalid", b"{}")):
                    counts[label] += grade(task, oracle, bad, size)["status"] == label
        require(set(counts.values()) == {32}, "trial count")
        totals[name] = counts
    return totals


def single(root, index, response=None):
    require(type(index) is int and 0 <= index < 32, "out of range")
    rtl, tasks, oracle = list(records(root))[index//4]
    task = tasks[index%4]
    if response is None:
        return render(read_file(root/"task.txt"), rtl, task)
    return json.dumps(grade(task, oracle, response, len(rtl.decode().splitlines()))).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path)
    parser.add_argument("extension", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--emit", nargs=2, metavar=("STRATUM", "INDEX"))
    mode.add_argument("--grade", nargs=2, metavar=("STRATUM", "INDEX"))
    args = parser.parse_args()
    roots = {"7E": args.legacy, "H": args.extension}
    try:
        audit(args.legacy, args.extension)
        if args.dry_run:
            print(json.dumps(dry_run(roots), sort_keys=True))
        else:
            name, number = args.emit or args.grade
            raw = sys.stdin.buffer.read(16385) if args.grade else None
            sys.stdout.buffer.write(single(roots[name], int(number), raw))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        parser.exit(1, "Private trial rejected.\n")


if __name__ == "__main__":
    main()
