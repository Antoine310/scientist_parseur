"""Private, offline evaluator for one paired block of the public RQ3 pilot."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json
from scripts.rtlprep_pilot import design

# Individual files from #415, artifact 16832065525.
PINS = {
    "w4-0": "ea07123873d49c99b736cec69b546ccbbf155460bee1b8bcb0b6720fabd91eae",
    "w4-1": "a32d39d3152ec0153c206a75edfb12b1088e730c48abd34356dfcc555b87f95e",
    "w8-0": "7ab23ac72193cae11ccb0e4ac54f20e87411f48a2d7e7e0b3876c197927baacc",
    "w8-1": "27623b367e52ea44109c4a06e457ba58e5a434ea5157053f769015990d3eca16",
}
PROMPT_SHA = "ced78789fdbf7555e09bc2c206a5325113a4e02bb654df97293adc8167cf2543"
PLAN = tuple(product(PINS, "ABCD", "ABC"))
METRICS = ("answer_exact", "cause_exact", "writes_exact", "load_trace_exact",
           "justification_exact", "citations_exact", "joint")


def references(root: Path) -> dict:
    refs = {}
    for variant, pin in PINS.items():
        raw = (root / f"{variant}.json").read_bytes()
        require(sha256(raw).hexdigest() == pin, "unrecognized pilot oracle")
        report = parse_json(raw)
        width = int(variant[1])
        clear_last = variant.endswith("-1")
        rtl = design(width, clear_last)
        source = sha256(rtl.encode()).hexdigest()
        require(source == report["public"]["source_sha256"], "RTL drift")
        observed = report["observations"]
        answers = {a["id"]: a for a in report["oracle"]}
        require([answers[q]["value"] for q in "ABCD"] == [
            observed[10], observed[13], observed[1], None] and observed[1] != observed[32],
            "oracle and simulation disagree")
        # Independent of the transition function and of the RTLPrep views.
        facts = {
            "A": ("load", [10 if clear_last else 11], [(1 << width)-1, 0, 0]),
            "B": ("clear" if clear_last else "load", [10, 11], [2, 3, 3]),
            "C": ("hold", [], None),
            "D": ("unknown_history", [], None),
        }
        for q, (cause, writes, trace) in facts.items():
            refs[variant, q] = dict(source_sha256=source, lines=len(rtl.splitlines()),
                                    cause=cause, writes=writes, load_trace=trace, **answers[q])
    return refs


def integers(value: object) -> bool:
    return type(value) is list and all(type(n) is int for n in value)


def grade(raw: str, ref: dict) -> dict:
    try:
        answer = parse_json(raw)
    except (ValueError, RecursionError):
        return {"status": "invalid_json"}
    if not isinstance(answer, dict) or set(answer) != {"value", "cause", "writes", "load_trace", "citations"}:
        return {"status": "invalid_schema"}
    value, trace, lines = answer["value"], answer["load_trace"], answer["citations"]
    if not ((value is None or type(value) is int)
            and answer["cause"] in ("reset", "load", "clear", "hold", "unknown_history")
            and integers(answer["writes"])
            and (trace is None or (integers(trace) and len(trace) == 3))
            and integers(lines) and len(lines) == len(set(lines))):
        return {"status": "invalid_schema"}
    required = set(ref["evidence"])
    cited = set(lines)
    facts = {k + "_exact": answer[k] == ref[k] for k in ("cause", "writes", "load_trace")}
    result = dict(status="scored", abstained=value is None, answer_exact=value == ref["value"],
                  missing_lines=sorted(required - cited), extra_lines=sorted(cited - required),
                  nonexistent_lines=sorted(i for i in cited if not 1 <= i <= ref["lines"]),
                  citations_exact=cited == required, justification_exact=all(facts.values()), **facts)
    result["joint"] = result["answer_exact"] and result["justification_exact"] and result["citations_exact"]
    return result


def summarize(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["status"] == "scored"]
    return dict(planned=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                successes={k: sum(r[k] for r in scored) for k in METRICS},
                expected_abstentions=sum(r["requires_abstention"] for r in rows),
                justified_abstentions=sum(r["requires_abstention"] and r["joint"] for r in scored),
                unnecessary_abstentions=sum(not r["requires_abstention"] and r["abstained"] for r in scored),
                unjustified_values=sum(r["requires_abstention"] and not r["abstained"] for r in scored))


def evaluate(root: Path, journal: bytes) -> dict:
    refs = references(root)
    entries = parse_json(journal.decode("utf-8"))
    require(type(entries) is list and len(entries) <= len(PLAN), "trial count")
    indexed = {}
    for trial in entries:
        require(isinstance(trial, dict) and set(trial) == {
            "variant", "question", "condition", "source_sha256", "status", "raw"}, "trial fields")
        key = trial["variant"], trial["question"], trial["condition"]
        require(key in PLAN and key not in indexed, "unknown or duplicate trial")
        require(trial["source_sha256"] == refs[key[:2]]["source_sha256"], "trial source")
        status = trial["status"]
        if status == "response":
            require(isinstance(trial["raw"], str), "raw response")
            indexed[key] = grade(trial["raw"], refs[key[:2]])
        else:
            require(status in ("timeout", "integration_error", "service_refusal", "budget_exceeded")
                    and trial["raw"] is None, "transport status")
            indexed[key] = dict(status=status)
    rows = []
    for v, q, c in PLAN:
        ref = refs[v, q]
        rows.append(dict(variant=v, question=q, condition=c, source_sha256=ref["source_sha256"],
                         requires_abstention=ref["value"] is None,
                         **indexed.get((v, q, c), {"status": "missing"})))
    return dict(schema="rq3_pilot_scores_v1", pilot_only=True, journal_sha256=sha256(journal).hexdigest(),
                oracle_sha256=dict(PINS), response_contract_sha256=PROMPT_SHA, rows=rows,
                conditions={c: summarize([r for r in rows if r["condition"] == c]) for c in "ABC"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("journal", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.oracle, args.journal.read_bytes()), sort_keys=True, indent=2))
