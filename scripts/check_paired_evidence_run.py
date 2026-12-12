"""Reconstruct the calibration gate and a paired score from recorded model replies."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.prepare_evidence_representation_tasks import FORMATS, ROOT, questions
from scripts.run_agent_calibration_pr250 import SPEC, summarize
from scripts.run_agent_pilot_pr246 import load
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS
from scripts.score_evidence_representation_tasks import score

RUN = ROOT / "benchmarks/runs/evidence-representation-pr279"
MODELS = {
    "1.5b": ("Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF@f86cb2c1fa58255f8052cc32aeede1b7482d4361",
             "cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046"),
    "3b": (f"{MODEL}@{REVISION}", WEIGHTS),
}


def calibration():
    summary = {}
    for label, (model, weights) in MODELS.items():
        path = RUN / f"calibration-{label}.json"
        data = load(path)
        require(data["model"] == model and data["weights_sha256"] == weights and data["runtime"] == RUNTIME
                and data["context"] == 8192 and data["spec_sha256"] == file_sha(SPEC), "calibration provenance")
        result = summarize(load(SPEC), data["completions"])
        require(result == data["result"], "recorded calibration score")
        summary[label] = {key: result[key] for key in ("exact", "total", "unknown_errors", "qualified")}
    require(not summary["1.5b"]["qualified"] and summary["3b"]["qualified"], "predeclared eligibility gate")
    return summary


def paired(packets):
    report = load(RUN / "paired-receipt.json")
    require(report["calibration_sha256"] == file_sha(RUN / "calibration-3b.json")
            and report["packet_receipt_sha256"] == file_sha(packets / "receipt.json"), "paired provenance")
    trials = load(RUN / "paired-trials.json")
    submission = trials["submission"]
    rows = submission["runs"]
    require(report["order"] == [[row["question"], row["format"]] for row in rows], "paired order")
    config_hash = sha256(json.dumps(report["configuration"], sort_keys=True, separators=(",", ":")).encode())
    require(submission["campaign"]["parameters_sha256"] == config_hash.hexdigest()
            and submission["campaign"]["model"] == MODEL and submission["campaign"]["revision"] == REVISION,
            "paired configuration identity")
    responses = trials["responses"]
    require(set(responses) == {f"{q['id']}-{mode}" for q in questions() for mode in FORMATS}, "paired raw inventory")
    for row in rows:
        record = responses[f"{row['question']}-{row['format']}"]
        response = record["response"]
        usage = response["usage"]
        choice, = response["choices"]
        require(row["elapsed_ms"] == record["elapsed_ms"] and usage["prompt_tokens_details"]["cached_tokens"] == 0
                and (row["input_tokens"], row["output_tokens"]) ==
                (usage["prompt_tokens"], usage["completion_tokens"]), "paired usage reconstruction")
        if row["status"] == "completed":
            actual = json.loads(choice["message"]["content"])
            expected = {key: row[key] for key in ("answer", "citations")}
            require(choice["finish_reason"] == "stop" and json.dumps(actual, sort_keys=True)
                    == json.dumps(expected, sort_keys=True), "paired answer reconstruction")
        elif row["status"] == "truncated":
            require(choice["finish_reason"] != "stop", "paired truncation status")
    result = score(packets, submission)
    return {
        "conditions": result["conditions"], "paired_vs_flat": result["paired_vs_flat"],
        "trial_cost": {mode: {key: sum(r[key] for r in rows if r["format"] == mode)
                              for key in ("input_tokens", "output_tokens", "elapsed_ms")} for mode in FORMATS},
        "raw_trials": len(responses),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = {"scope": "public_development_model_pilot", "calibration": calibration()}
    if args.packets is not None:
        result["paired"] = paired(args.packets)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
