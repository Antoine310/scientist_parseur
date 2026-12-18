"""Private host. Materialize at most one context per configuration and arm."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.native_ledger import require
from scripts.h_isolation import render
from scripts.h_receipt import audit
from scripts.h_verify import records
from scripts.h_views import ARMS, build, message
from scripts.verify_rq3_reserve import read_file


def prepare(rtl, mode):
    start = perf_counter_ns()
    try:
        lines, source = build(rtl, mode)
    except (ValueError, RuntimeError, TypeError, KeyError, AttributeError) as exc:
        return [], None, perf_counter_ns()-start, type(exc).__name__
    return lines, source, perf_counter_ns()-start, None


def trials(root):
    instructions = read_file(root/"task.txt")
    for group, (rtl, tasks, oracle) in enumerate(records(root)):
        for mode in ARMS:
            lines, source, construction, error = prepare(rtl, mode)
            for i, task in enumerate(tasks):
                start = perf_counter_ns()
                buf = None if error else message(instructions, task, mode, source)
                elapsed = perf_counter_ns()-start
                if mode == "R0":
                    require(buf == render(instructions, rtl, task), "baseline drift")
                support = oracle["answers"][task["id"]]["support"]
                yield dict(index=group*4+i, mode=mode, raw=buf, error=error,
                           build_ns=construction if i == 0 else 0, render_ns=elapsed,
                           missing=len(set(support)-set(lines)))


def report(roots):
    result = {}
    for key, root in roots.items():
        stats = {m: dict(total=0, unavailable=0, incomplete=0) for m in ARMS}
        for row in trials(root):
            r = stats[row["mode"]]
            r["total"] += 1
            r["unavailable"] += int(bool(row["error"]))
            r["incomplete"] += int(not row["error"] and row["missing"] > 0)
        require(all(r["total"] == 32 for r in stats.values()), "denominator")
        result[key] = stats
    return result


def emit(root, mode, index):
    require(mode in ARMS and type(index) is int and 0 <= index < 32, "request")
    rtl, tasks, _ = list(records(root))[index//4]
    _, src = build(rtl, mode)
    return message(read_file(root/"task.txt"), tasks[index%4], mode, src)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path)
    parser.add_argument("extension", type=Path)
    parser.add_argument("--emit", nargs=3, metavar=("STRATUM", "ARM", "INDEX"))
    args = parser.parse_args()
    roots = {"7E": args.legacy, "H": args.extension}
    try:
        audit(args.legacy, args.extension)
        if args.emit:
            key, mode, index = args.emit
            sys.stdout.buffer.write(emit(roots[key], mode, int(index)))
        else:
            print(json.dumps(report(roots), sort_keys=True))
    except Exception:
        parser.exit(1, "Private matrix rejected.\n")
