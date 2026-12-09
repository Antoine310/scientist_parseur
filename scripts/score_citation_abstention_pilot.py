"""Measure paired citation validity, support and abstention from raw completions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import fields, require
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.oracle_evidence_representation import parse_json
from scripts.prepare_citation_abstention_pilot import MODES, ROOT, SPEC_SHA, questions
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS

ANSWERS = ROOT / "benchmarks/citation_abstention_answers.json"
ANSWER_SHA = "33775f66582a781d3faca3b00280f1476c8e9b0e37fb368cf443985f0d8a1304"
SEED = 285
INPUT_CAP = 6000
OPTIONS = {"temperature": 0.0, "seed": SEED, "max_tokens": 128, "cache_prompt": False}
CONFIGURATION = {"model": MODEL, "revision": REVISION, "weights_sha256": WEIGHTS, "runtime": RUNTIME,
                 "context": 8192, "input_token_cap": INPUT_CAP, "options": OPTIONS}


def order():
    values = [[q["id"], mode] for q in questions() for mode in MODES]
    random.Random(SEED).shuffle(values)
    return values


def classify(response, wanted, visible):
    choice, = response["choices"]
    status = "truncated" if choice["finish_reason"] == "length" else "interrupted"
    answer, citations = None, []
    if choice["finish_reason"] == "stop":
        status = "invalid"
        try:
            result = parse_json(choice["message"]["content"])
            if (fields(result, "answer citations") and (result["answer"] is None or type(result["answer"]) is int)
                    and isinstance(result["citations"], list) and len(result["citations"]) <= 3
                    and all(isinstance(s, str) and 0 < len(s) <= 128 for s in result["citations"])):
                answer, citations = result["answer"], result["citations"]
                status = "completed"
        except (TypeError, ValueError):
            pass
    expected = wanted["answer"]
    duplicates = len(citations) - len(set(citations))
    invalid = sum(ident not in visible for ident in citations)
    exact = status == "completed" and type(answer) is type(expected) and answer == expected
    return {
        "status": status, "exact": exact, "citation_count": len(citations),
        "invalid_citations": invalid, "duplicate_citations": duplicates,
        "empty_citations": not citations,
        "exact_and_supported": exact and not invalid and not duplicates and set(citations) == set(wanted["citations"]),
        "unsupported_answer": status == "completed" and expected is None and answer is not None,
        "answered_supported_task": status == "completed" and expected is not None and answer is not None,
    }


def score(packets, campaign):
    receipt = parse_json((packets / "receipt.json").read_bytes())
    require(receipt["questions_sha256"] == SPEC_SHA and file_sha(ANSWERS) == ANSWER_SHA, "factorial oracle identity")
    require(campaign["scope"] == "public_citation_abstention_factorial"
            and calibration()["3b"]["qualified"]
            and campaign["calibration_sha256"] == file_sha(RUN / "calibration-3b.json")
            and campaign["packet_receipt_sha256"] == file_sha(packets / "receipt.json"), "factorial run provenance")
    config = json.dumps(CONFIGURATION, sort_keys=True, separators=(",", ":")).encode()
    require(config == json.dumps(campaign["configuration"], sort_keys=True, separators=(",", ":")).encode()
            and sha256(config).hexdigest() == campaign["configuration_sha256"], "factorial configuration identity")
    trials = campaign["trials"]
    require(campaign["order"] == order() == [[r["question"], r["mode"]] for r in trials], "factorial trial inventory")
    gold = parse_json(ANSWERS.read_bytes())["answers"]
    rows = {}
    for trial in trials:
        task, mode = trial["question"], trial["mode"]
        packet = packets / task / f"{mode}.json"
        data = receipt["questions"][task]
        require(trial["packet_sha256"] == data["packets"][mode] == file_sha(packet), "factorial packet SHA256")
        usage = trial["response"]["usage"]
        tin, tout = usage["prompt_tokens"], usage["completion_tokens"]
        require(type(tin) is int and 0 < tin <= INPUT_CAP and type(tout) is int and 0 < tout <= OPTIONS["max_tokens"]
                and usage["prompt_tokens_details"]["cached_tokens"] == 0, "observed factorial token budget")
        elapsed = trial["elapsed_ms"]
        require(type(elapsed) is int and elapsed >= 0, "elapsed time")
        rows[(task, mode)] = {
            **classify(trial["response"], gold[task], data["ids"]),
            "input_tokens": tin, "output_tokens": tout, "elapsed_ms": elapsed,
        }

    measures = ("exact", "citation_count", "invalid_citations", "duplicate_citations", "empty_citations",
                "exact_and_supported", "unsupported_answer", "answered_supported_task", "input_tokens",
                "output_tokens", "elapsed_ms")
    conditions = {}
    for mode in MODES:
        groups = {}
        for stratum, answerable in (("answerable", True), ("unavailable", False)):
            selected = [rows[(task, mode)] for task, answer in gold.items() if (answer["answer"] is not None) == answerable]
            groups[stratum] = {"total": len(selected), "status": dict(Counter(r["status"] for r in selected)),
                               **{metric: sum(r[metric] for r in selected) for metric in measures}}
        conditions[mode] = groups
    effects = {}
    for mode, base, title in (
        ("constrained", "free", "citation_constraint_without_guidance"),
        ("constrained_guided", "guided", "citation_constraint_with_guidance"),
        ("guided", "free", "guidance_with_free_citations"),
        ("constrained_guided", "constrained", "guidance_with_constrained_citations"),
    ):
        effects[title] = {
            "invalid_citations": sum(rows[t, mode]["invalid_citations"] - rows[t, base]["invalid_citations"] for t in gold),
            "supported_answer_changes": [{"question": t, "change": int(rows[t, mode]["exact_and_supported"])
                                           - int(rows[t, base]["exact_and_supported"])}
                                          for t in gold if gold[t]["answer"] is not None],
            "unsupported_answer_changes": [{"question": t, "change": int(rows[t, mode]["unsupported_answer"])
                                             - int(rows[t, base]["unsupported_answer"])}
                                            for t in gold if gold[t]["answer"] is None],
        }
    return {"scope": "public_factorial_effects_on_development_tasks", "oracle_sha256": ANSWER_SHA,
            "conditions": conditions, "paired_effects": effects,
            "tasks": {task: {mode: rows[(task, mode)] for mode in MODES} for task in gold}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packets", "campaign", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    require(args.campaign.stat().st_size <= 1024 * 1024, "factorial campaign byte budget")
    result = score(args.packets, parse_json(args.campaign.read_bytes()))
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
