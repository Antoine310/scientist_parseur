"""Evaluate the frozen paired development packets with the calibrated 3B model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
from time import perf_counter

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.prepare_evidence_representation_tasks import FORMATS, QUESTIONS_SHA, questions
from scripts.run_agent_calibration_pr250 import SPEC, summarize
from scripts.run_agent_pilot_pr246 import dump, load
from scripts.run_local_agent_pr249 import call
from scripts.score_evidence_representation_tasks import score

MODEL = "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF"
REVISION = "f74adce6aa16316c625447af059dbebe4983757c"
WEIGHTS = "724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7"
RUNTIME = "b13072-ad10e73c0"
INPUT = 6000
OUTPUT = 128
SEED = 279


def response_format(kind):
    return {"type": "json_schema", "json_schema": {
        "name": "answer", "strict": True,
        "schema": {"type": "object", "properties": {
            "answer": {"type": [kind, "null"]},
            "citations": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        }, "required": ["answer", "citations"], "additionalProperties": False},
    }}


def run(packets, calibration, out, *, port):
    gate = load(calibration)
    require(gate["spec_sha256"] == file_sha(SPEC) and gate["model"] == f"{MODEL}@{REVISION}"
            and gate["weights_sha256"] == WEIGHTS and gate["runtime"] == RUNTIME
            and gate["context"] == 8192, "calibration provenance")
    checked = summarize(load(SPEC), gate["completions"])
    require(checked == gate["result"] and checked["qualified"], "model calibration gate")
    server = call(port, "props")
    weights = Path(server["model_path"])
    require(file_sha(weights) == WEIGHTS and server["build_info"] == RUNTIME
            and server["total_slots"] == 1 and server["default_generation_settings"]["n_ctx"] == 8192,
            "paired runner identity")
    receipt = load(packets / "receipt.json")
    require(receipt["questions_sha256"] == QUESTIONS_SHA, "paired question SHA256")
    config = {"temperature": 0.0, "seed": SEED, "max_tokens": OUTPUT, "cache_prompt": False}
    fingerprint = {"revision": REVISION, "weights_sha256": WEIGHTS, "runtime": RUNTIME,
                   "context": 8192, "options": config, "response_formats": [response_format(k) for k in ("integer", "boolean")]}
    parameters = sha256(json.dumps(fingerprint, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    order = [(q, variant) for q in questions() for variant in FORMATS]
    random.Random(SEED).shuffle(order)
    out.mkdir(parents=True)
    dump(out / "receipt.json", {"scope": "public_paired_development_run", "configuration": fingerprint,
                                "calibration_sha256": file_sha(calibration),
                                "packet_receipt_sha256": file_sha(packets / "receipt.json"),
                                "order": [[q["id"], mode] for q, mode in order]})
    observations = []
    for q, mode in order:
        key = q["id"]
        package = packets / key / f"{mode}.json"
        digest = receipt["questions"][key]["packets"][mode]["sha256"]
        require(file_sha(package) == digest, "trial packet SHA256")
        request = {"model": server["model_alias"], **load(package), **config,
                   "response_format": response_format(q["kind"])}
        start = perf_counter()
        response = call(port, "v1/chat/completions", request)
        elapsed = round(1000 * (perf_counter() - start))
        dump(out / f"{key}-{mode}.raw.json", {"response": response, "elapsed_ms": elapsed})
        usage = response["usage"]
        require(usage["prompt_tokens_details"]["cached_tokens"] == 0, "paired trial reused cached prompt")
        choice, = response["choices"]
        state = "completed" if choice["finish_reason"] == "stop" else "truncated"
        answers = {"answer": None, "citations": []}
        if state == "completed":
            try:
                submitted = json.loads(choice["message"]["content"])
                require(submitted.keys() == answers.keys(), "answer shape")
                answers = submitted
            except (TypeError, ValueError, AttributeError):
                state = "error"
        observations.append({"question": key, "format": mode, "status": state, "packet_sha256": digest,
                             **answers, "input_tokens": usage["prompt_tokens"],
                             "output_tokens": usage["completion_tokens"], "elapsed_ms": elapsed})
        dump(out / "partial-trials.json", observations)
        print(key, mode, state, usage["prompt_tokens"], usage["completion_tokens"], flush=True)
    submission = {"schema_version": 1, "campaign": {"model": MODEL, "revision": REVISION,
                  "parameters_sha256": parameters, "input_token_cap": INPUT, "output_token_cap": OUTPUT},
                  "runs": observations}
    dump(out / "submission.json", submission)
    result = score(packets, submission)
    dump(out / "scores.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packets", "calibration", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--port", type=int, default=19333)
    a = parser.parse_args()
    run(a.packets, a.calibration, a.out, port=a.port)


if __name__ == "__main__":
    main()
