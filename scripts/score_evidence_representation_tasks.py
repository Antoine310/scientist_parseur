"""Score typed answers, evidence citations and abstention on paired development tasks."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import fields, hex_digest, require, text
from scripts.oracle_evidence_representation import parse_json
from scripts.prepare_evidence_representation_tasks import FORMATS, QUESTIONS_SHA, ROOT, questions

ANSWERS = ROOT / "benchmarks/evidence_representation_answers.json"
ANSWERS_SHA = "f338d35274c1e755b0eb1cc1fa95c845cc352ec2189fc3e4978a26b5a3f9ca50"
TYPES = {"integer": int, "boolean": bool}
STATUSES = ("completed", "truncated", "timed_out", "refused", "error")


def score(packets, submission):
    receipt = parse_json((packets / "receipt.json").read_bytes())
    require(receipt["questions_sha256"] == QUESTIONS_SHA, "submission task manifest")
    require(file_sha(ANSWERS) == ANSWERS_SHA, "scoring oracle SHA256")
    gold = parse_json(ANSWERS.read_bytes())["answers"]
    require(fields(submission, "schema_version campaign runs") and type(submission["schema_version"]) is int
            and submission["schema_version"] == 1, "submission schema")
    campaign = submission["campaign"]
    require(fields(campaign, "model revision parameters_sha256 input_token_cap output_token_cap")
            and text(campaign["model"], 256) and text(campaign["revision"], 256)
            and hex_digest(campaign["parameters_sha256"], 64), "campaign identity")
    require(all(type(campaign[k]) is int and 0 < campaign[k] <= 131072
                for k in ("input_token_cap", "output_token_cap")), "campaign token budget")
    require(isinstance(submission["runs"], list), "submission run inventory")
    tasks = {q["id"]: q for q in questions()}
    rows = {}
    for trial in submission["runs"]:
        require(fields(trial, "question format packet_sha256 status answer citations input_tokens output_tokens elapsed_ms"),
                "run fields")
        key, mode, status = trial["question"], trial["format"], trial["status"]
        require(text(key, 128) and key in tasks and text(mode, 64) and mode in FORMATS
                and (key, mode) not in rows and status in STATUSES, "run identity")
        expected = receipt["questions"][key]["packets"][mode]["sha256"]
        require(trial["packet_sha256"] == expected == file_sha(packets / key / f"{mode}.json"),
                "submission packet SHA256")
        require(type(trial["elapsed_ms"]) is int and trial["elapsed_ms"] >= 0, "elapsed time")
        for field in ("input", "output"):
            used = trial[f"{field}_tokens"]
            require((used is None and status != "completed")
                    or (type(used) is int and 0 < used <= campaign[f"{field}_token_cap"]),
                    "submitted token budget")
        value, citations = trial["answer"], trial["citations"]
        require(isinstance(citations, list) and len(citations) <= 16
                and all(text(c, 128) for c in citations) and len(citations) == len(set(citations)),
                "citation list")
        require(status == "completed" or (value is None and not citations), "incomplete run contains scored output")
        answer = gold[key]
        valid_type = value is None or type(value) is TYPES[tasks[key]["kind"]]
        exact = status == "completed" and valid_type and type(value) is type(answer["answer"]) and value == answer["answer"]
        exact_citations = status == "completed" and set(citations) == set(answer["citations"])
        rows[(key, mode)] = {"status": status, "valid_type": valid_type, "exact": exact,
                             "exact_citations": exact_citations, "fully_supported": exact and exact_citations,
                             "unsupported_answer": status == "completed" and answer["answer"] is None and value is not None}
    require(rows.keys() == {(key, mode) for key in tasks for mode in FORMATS}, "complete paired run inventory")
    conditions = {}
    for mode in FORMATS:
        counts = {}
        for task in ("lookup", "composition", "insufficient"):
            selected = [rows[key, mode] for key, q in tasks.items() if q["task"] == task]
            counts[task] = {
                "total": len(selected), **{field: sum(row[field] for row in selected) for field in
                                            ("exact", "exact_citations", "fully_supported", "unsupported_answer")},
                "statuses": dict(Counter(row["status"] for row in selected)),
            }
        conditions[mode] = counts
    pairs = {}
    for mode in ("grouped_json", "grouped_text"):
        differences = [int(rows[key, mode]["fully_supported"]) - int(rows[key, "flat"]["fully_supported"])
                       for key in tasks]
        pairs[mode] = {"better": differences.count(1), "same": differences.count(0), "worse": differences.count(-1)}
    return {"scope": "paired_development_scores", "oracle_sha256": ANSWERS_SHA, "campaign": campaign,
            "conditions": conditions, "paired_vs_flat": pairs,
            "questions": {key: {mode: rows[key, mode] for mode in FORMATS} for key in tasks}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", required=True, type=Path)
    parser.add_argument("--submission", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    require(args.submission.stat().st_size <= 1024 * 1024, "submission byte budget")
    result = score(args.packets, parse_json(args.submission.read_bytes()))
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
