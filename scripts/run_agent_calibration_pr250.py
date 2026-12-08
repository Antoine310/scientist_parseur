"""Measure standalone literal and RTL controls on a pinned local model."""
import argparse
import json
from pathlib import Path
import random

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.run_agent_pilot_pr246 import dump, load
from scripts.run_local_agent_pr249 import MODEL, MODEL_SHA256, call

SPEC = Path(__file__).resolve().parents[1] / "benchmarks/agent_calibration_v1.json"
SYSTEM = "Answer the single question using only the supplied source. Use null when the source is insufficient."
TYPE = {"integer": int, "boolean": bool}


def prompt(case):
    return f"Source:\n{case['source']}\n\nQuestion: {case['question']}\nReturn an {case['kind']} value or null."


def options(kind, output_cap):
    return {
        "temperature": 0.0, "seed": 250, "max_tokens": output_cap, "cache_prompt": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "answer", "strict": True,
                "schema": {"type": "object", "properties": {"answer": {"type": [kind, "null"]}},
                           "required": ["answer"], "additionalProperties": False},
            },
        },
    }


def summarize(spec, completions):
    require(set(completions) == {case["id"] for case in spec["cases"]}, "control inventory")
    items = {}
    for case in spec["cases"]:
        completion = completions[case["id"]]
        choice, = completion["choices"]
        usage = completion["usage"]
        require(usage["prompt_tokens_details"]["cached_tokens"] == 0, "prompt cache used")
        require(0 < usage["prompt_tokens"] <= spec["input_token_cap"]
                and 0 < usage["completion_tokens"] <= spec["output_token_cap"], "control token budget")
        value = None
        status = "incomplete"
        if choice["finish_reason"] == "stop":
            value = json.loads(choice["message"]["content"])["answer"]
            status = "valid" if value is None or type(value) is TYPE[case["kind"]] else "invalid_type"
        expected = case["expected"]
        items[case["id"]] = {
            "status": status, "answer": value,
            "exact": status == "valid" and type(value) is type(expected) and value == expected,
            "unsupported_answer": status == "valid" and expected is None and value is not None,
        }
    exact = sum(item["exact"] for item in items.values())
    unknown_errors = sum(not items[case["id"]]["exact"] for case in spec["cases"] if case["expected"] is None)
    return {
        "exact": exact, "total": len(items), "unknown_errors": unknown_errors,
        "qualified": exact >= spec["minimum_exact"] and unknown_errors == 0,
        "cases": items,
    }


def run(model, out, *, port=19331, model_name=MODEL, weights_sha256=MODEL_SHA256,
        disable_thinking=False):
    require(file_sha(model) == weights_sha256, "model weight file SHA256")
    props = call(port, "props")
    require(Path(props["model_path"]).resolve() == model.resolve(), "server model path")
    require(props["total_slots"] == 1, "one slot required")
    spec = load(SPEC)
    order = list(spec["cases"])
    random.Random(250).shuffle(order)
    completions = {}
    for case in order:
        template = {"chat_template_kwargs": {"enable_thinking": False}} if disable_thinking else {}
        completions[case["id"]] = call(port, "v1/chat/completions", {
            "model": props["model_alias"],
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(case)}],
            **options(case["kind"], spec["output_token_cap"]), **template,
        })
    result = summarize(spec, completions)
    dump(out, {
        "model": model_name, "weights_sha256": weights_sha256, "runtime": props["build_info"],
        "context": props["default_generation_settings"]["n_ctx"], "spec_sha256": file_sha(SPEC),
        "order": [case["id"] for case in order], "disable_thinking": disable_thinking,
        "completions": completions, "result": result,
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model-name", default=MODEL)
    parser.add_argument("--weights-sha256", default=MODEL_SHA256)
    parser.add_argument("--port", type=int, default=19331)
    parser.add_argument("--disable-thinking", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.model, args.out, port=args.port, model_name=args.model_name,
                         weights_sha256=args.weights_sha256, disable_thinking=args.disable_thinking), indent=2))


if __name__ == "__main__":
    main()
