"""Run the frozen three-condition pilot against a local llama.cpp server."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
from time import perf_counter
from urllib import request

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.run_agent_pilot_pr246 import PILOT, VARIANTS, dump, load, score

MODEL = "Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF@ebb2015119c907b064c512bf053e945850b5875f"
MODEL_SHA256 = "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32"
SYSTEM = "Answer all supplied questions using one JSON object keyed by question ID and the format specified in the input."


def response_format(ids):
    entry = {
        "type": "object",
        "properties": {
            "answer": {"type": ["integer", "boolean", "null"]},
            "citations": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        },
        "required": ["answer", "citations"], "additionalProperties": False,
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "answers", "strict": True,
            "schema": {"type": "object", "properties": dict.fromkeys(ids, entry),
                       "required": ids, "additionalProperties": False},
        },
    }


def call(port, endpoint, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    message = request.Request(f"http://127.0.0.1:{port}/{endpoint}", data,
                              headers={"Content-Type": "application/json"})
    with request.urlopen(message, timeout=600) as reply:
        return json.load(reply)


def run(packets, out, *, port, model, order_seed):
    require(file_sha(model) == MODEL_SHA256, "model weight file SHA256")
    server = call(port, "props")
    require(Path(server["model_path"]).resolve() == model.resolve(), "server model path")
    require(server["build_info"] == "b13072-ad10e73c0"
            and server["total_slots"] == 1
            and server["default_generation_settings"]["n_ctx"] == 32768, "server runtime configuration")
    require(out.resolve() != packets.resolve() and not out.exists(), "new output directory required")
    out.mkdir(parents=True)
    spec = load(PILOT)
    receipt = load(packets / "receipt.json")
    require(receipt["question_manifest_sha256"] == file_sha(PILOT), "question manifest changed")
    ids = [row["id"] for row in spec["questions"]]
    model_options = {
        "temperature": 0.0, "seed": 249, "max_tokens": receipt["output_token_cap"],
        "response_format": response_format(ids), "cache_prompt": False,
    }
    fingerprint = {
        "model": MODEL, "weights_sha256": MODEL_SHA256, "quantization": "Q4_K_M",
        "runtime": "llama.cpp b13072 (ad10e73c0)", "device": "CPU", "threads": 3,
        "context": 32768, "system": SYSTEM, "request_options": model_options,
    }
    digest = sha256(json.dumps(fingerprint, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    order = list(VARIANTS)
    random.Random(order_seed).shuffle(order)
    dump(out / "receipt.json", {
        "parameters_sha256": digest, "parameters": fingerprint, "execution_order": order, "order_seed": order_seed,
        "packets": receipt,
    })
    submissions = {}
    for mode in order:
        packet = packets / f"{mode}.json"
        require(file_sha(packet) == receipt["packets"][mode], f"{mode} packet changed")
        content = json.dumps(load(packet), ensure_ascii=False, separators=(",", ":"))
        timestamp = perf_counter()
        response = call(port, "v1/chat/completions", {
            "model": str(model), "messages": [
                {"role": "system", "content": SYSTEM}, {"role": "user", "content": content},
            ], **model_options,
        })
        dump(out / f"{mode}-completion.json", {"response": response,
                                              "elapsed_seconds": round(perf_counter() - timestamp, 3)})
        choice, = response["choices"]
        require(choice["finish_reason"] == "stop", f"{mode} completion truncated or interrupted")
        payload = {
            "model": MODEL, "packet_sha256": file_sha(packet), "parameters_sha256": digest,
            "input_tokens": response["usage"]["prompt_tokens"],
            "output_tokens": response["usage"]["completion_tokens"],
            "answers": json.loads(choice["message"]["content"]),
        }
        submissions[mode] = payload
        dump(out / f"{mode}.json", payload)
        print(mode, payload["input_tokens"], payload["output_tokens"], flush=True)
    results = score(spec["questions"], receipt, submissions)
    dump(out / "scores.json", results)
    return {mode: row["counts"] for mode, row in results.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packets", "out", "model"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--port", type=int, default=19331)
    parser.add_argument("--order-seed", type=int, default=249)
    args = parser.parse_args()
    print(json.dumps(run(args.packets, args.out, port=args.port, model=args.model, order_seed=args.order_seed)))


if __name__ == "__main__":
    main()
