"""Score typed answers with modality-specific citation and availability oracles."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import fields, require
from scripts.oracle_evidence_representation import parse_json
from scripts.prepare_opentitan_arbiter_tasks import FORMATS, ROOT, SPEC_SHA, questions

ANSWERS = ROOT / "benchmarks/opentitan_arbiter_answers.json"
ANSWER_SHA = "340c0dcf5e44b33214de5c4e889c58d80b6ebd259cc2449da014f798a94249e1"
INPUT_CAP = 6000
OUTPUT_CAP = 128
CITATION = re.compile(r"(prim_(?:arbiter_ppc|leading_one_ppc)\.sv):([0-9]{1,3})")


def evaluate_citations(citations, expected, mode, receipt):
    if mode == "evidence":
        supplied = set(citations)
        return supplied <= set(receipt["evidence_ids"]), supplied == set(expected["ids"])
    visible = receipt["visible_lines"][mode]
    locations = []
    for value in citations:
        match = CITATION.fullmatch(value)
        if match is None or int(match[2]) not in visible.get(match[1], []):
            return False, False
        locations.append((match[1], int(match[2])))
    if len(set(locations)) != len(locations):
        return False, False
    ranges = expected["ranges"]
    valid_hits = [{i for i, (file, lo, hi) in enumerate(ranges) if name == file and lo <= line <= hi}
                  for name, line in locations]
    return True, all(valid_hits) and set().union(*valid_hits) == set(range(len(ranges)))


def score(packets, trials):
    receipt = parse_json((packets / "receipt.json").read_bytes())
    require(receipt["questions_sha256"] == SPEC_SHA and file_sha(ANSWERS) == ANSWER_SHA, "trial oracle identity")
    gold = parse_json(ANSWERS.read_bytes())["answers"]
    tasks = {q["id"]: q for q in questions()}
    rows = {}
    for trial in trials:
        require(fields(trial, "question mode packet_sha256 elapsed_ms response"), "trial shape")
        key, mode = trial["question"], trial["mode"]
        require(key in tasks and mode in FORMATS and (key, mode) not in rows, "paired trial identity")
        require(trial["packet_sha256"] == receipt["packets"][key][mode] == file_sha(packets / key / f"{mode}.json"),
                "paired packet SHA256")
        require(type(trial["elapsed_ms"]) is int and trial["elapsed_ms"] >= 0, "observed trial time")
        usage = trial["response"]["usage"]
        input_tokens, output_tokens = usage["prompt_tokens"], usage["completion_tokens"]
        require(usage["prompt_tokens_details"]["cached_tokens"] == 0
                and 0 < input_tokens <= INPUT_CAP and 0 < output_tokens <= OUTPUT_CAP, "observed token budget")
        response, = trial["response"]["choices"]
        state = "truncated"
        value, citations = None, []
        if response["finish_reason"] == "stop":
            state = "invalid"
            try:
                output = parse_json(response["message"]["content"])
                if (fields(output, "answer citations") and (output["answer"] is None or type(output["answer"]) is int)
                        and isinstance(output["citations"], list) and len(output["citations"]) <= 3
                        and all(isinstance(s, str) and 0 < len(s) <= 128 for s in output["citations"])
                        and len(set(output["citations"])) == len(output["citations"])):
                    value, citations = output["answer"], output["citations"]
                    state = "completed"
            except (TypeError, ValueError):
                pass
        expected = gold[key]["evidence" if mode == "evidence" else "rtl"]
        valid_citations, full_support = evaluate_citations(citations, expected, mode, receipt)
        exact = state == "completed" and type(value) is type(expected["answer"]) and value == expected["answer"]
        rows[(key, mode)] = {"exact": exact, "state": state, "valid_citations": state == "completed" and valid_citations,
                             "fully_supported": exact and valid_citations and full_support,
                             "unsupported_answer": state == "completed" and expected["answer"] is None and value is not None,
                             "expected_abstention": expected["answer"] is None,
                             "elapsed_ms": trial["elapsed_ms"], "input_tokens": input_tokens, "output_tokens": output_tokens}
    require(rows.keys() == {(q, mode) for q in tasks for mode in FORMATS}, "complete paired trial inventory")
    counts = {}
    for mode in FORMATS:
        categories = {}
        for stratum in ("common", "unavailable", "rtl_only", "evidence_only"):
            subset = [rows[(key, mode)] for key, task in tasks.items() if task["task"] == stratum]
            categories[stratum] = {"total": len(subset), "states": dict(Counter(r["state"] for r in subset)),
                                   **{k: sum(r[k] for r in subset)
                                      for k in ("exact", "fully_supported", "unsupported_answer", "expected_abstention",
                                                "input_tokens", "output_tokens", "elapsed_ms")}}
        counts[mode] = categories
    return {"scope": "public_opentitan_arbiter_pilot", "questions_sha256": SPEC_SHA,
            "oracle_sha256": ANSWER_SHA, "conditions": counts,
            "tasks": {key: {mode: rows[(key, mode)] for mode in FORMATS} for key in tasks}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("packets", "trials", "out"):
        parser.add_argument("--" + path, required=True, type=Path)
    args = parser.parse_args()
    require(args.trials.stat().st_size <= 1024 * 1024, "trial byte budget")
    result = score(args.packets, parse_json(args.trials.read_bytes())["trials"])
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
