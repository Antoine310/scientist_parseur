"""Read-only check of the authors' offline fidelity and synthetic 200-file runs."""
import json
from pathlib import Path
from statistics import median
import sys

from rtlprep.native_ledger import require

# Checked against the pinned suite's declarations, macro body and instance sites.
PARENTS = {"fifo": ["macro_top", "plain_top"], "sram_ctrl": [],
           "ALU": ["vhdl_user"], "dual_leaf": ["dup_top"]}


def fidelity(doc):
    rows = doc["cases"]
    require(len(rows) == len(PARENTS) and {r["target"] for r in rows} == set(PARENTS), "suite")
    result = {"cases": len(rows)}
    for arm in ("graph", "grep"):
        flags = []
        for row in rows:
            expected = PARENTS[row["target"]]
            require(sorted(row["expected"]) == expected, "oracle drift")
            correct = sorted(row[arm+"_answer"]) == expected
            require(correct is row[arm+"_correct"], "verdict")
            flags.append(correct)
        result[arm+"_correct"] = sum(flags)
    require(result == doc["summary"], "fidelity summary")
    return result


def context(doc):
    require(doc["tokenizer"] == "heuristic(chars/4)" and doc["baseline_max_files"] == 10,
            "pricing")
    corpus = doc["corpus"]
    require(corpus["files"] == 200 and corpus["bytes"] == 39069
            and not corpus["indexed_but_missing_on_disk"], "synthetic corpus")
    rows = doc["rows"]
    keys = {(r["question"], r["target"]) for r in rows}
    require(len(rows) == len(keys) == 11, "questions")
    require(keys == {(q, f"leaf_{i:05d}") for q, count in (("who-instantiates", 3),
                     ("port-map", 2), ("impact", 2)) for i in range(count)} | {
        ("hierarchy", "top"), ("find-signal-drivers", "y"), ("find-signal-drivers", "taps"),
        ("clock-domains", "<whole design>")}, "targets")
    ratios, excluded, losses = [], [], []
    graph = baseline = 0
    for row in rows:
        key = [row["question"], row["target"]]
        require(row["error"] is None and row["scored"] is (not row["graph_empty"]), "status")
        # Character counts are byte counts only on this ASCII fixture.
        for arm in ("graph", "baseline"):
            size = row[arm+"_bytes"]
            require(type(size) is int and size >= 0 and (size+3)//4 == row[arm+"_tokens"], "price")
        if not row["scored"]:
            excluded.append(key)
            continue
        g, b = row["graph_tokens"], row["baseline_tokens"]
        require(b > 0, "zero baseline")
        graph += g
        baseline += b
        if g > b:
            losses.append(key)
        ratios.append(100*(b-g)/b)
    require(excluded == [["clock-domains", "<whole design>"]], "exclusions")
    summary = dict(questions=11, questions_scored=10, questions_excluded=1,
                   median_saved_pct=round(median(ratios), 2),
                   total_saved_pct=round(100*(baseline-graph)/baseline, 2))
    require(summary == doc["summary"], "context summary")
    return dict(summary=summary, graph=graph, baseline=baseline, excluded=excluded, losses=losses)


if __name__ == "__main__":
    f, c = (json.loads(Path(p).read_bytes()) for p in sys.argv[1:])
    print(json.dumps(dict(fidelity=fidelity(f), context=context(c)), sort_keys=True))
