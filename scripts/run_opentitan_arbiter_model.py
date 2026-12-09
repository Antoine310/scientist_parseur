"""Run three pinned OpenTitan contexts against the already calibrated local model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
from time import perf_counter

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.prepare_opentitan_arbiter_tasks import FORMATS, SPEC_SHA, questions
from scripts.run_agent_pilot_pr246 import dump, load
from scripts.run_local_agent_pr249 import call
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS, response_format
from scripts.score_opentitan_arbiter_tasks import INPUT_CAP, OUTPUT_CAP, score

SEED = 282


def run(packets, out, *, port):
    require(calibration()["3b"]["qualified"], "model calibration gate")
    server = call(port, "props")
    require(file_sha(Path(server["model_path"])) == WEIGHTS and server["build_info"] == RUNTIME
            and server["total_slots"] == 1 and server["default_generation_settings"]["n_ctx"] == 8192,
            "paired runner identity")
    receipt = load(packets / "receipt.json")
    require(receipt["questions_sha256"] == SPEC_SHA, "OpenTitan question identity")
    options = {"temperature": 0.0, "seed": SEED, "max_tokens": OUTPUT_CAP,
               "cache_prompt": False, "response_format": response_format("integer")}
    configuration = {
        "model": MODEL, "revision": REVISION, "weights_sha256": WEIGHTS, "runtime": RUNTIME,
        "context": 8192, "input_token_cap": INPUT_CAP, "options": options,
    }
    parameters = sha256(json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    order = [(q["id"], mode) for q in questions() for mode in FORMATS]
    random.Random(SEED).shuffle(order)
    out.mkdir(parents=True)
    records = {"scope": "public_opentitan_development_run", "configuration": configuration,
               "parameters_sha256": parameters, "calibration_sha256": file_sha(RUN / "calibration-3b.json"),
               "packet_receipt_sha256": file_sha(packets / "receipt.json"), "order": order, "trials": []}
    dump(out / "receipt.json", records)
    for task, mode in order:
        packet = packets / task / f"{mode}.json"
        digest = receipt["packets"][task][mode]
        require(file_sha(packet) == digest, "trial packet SHA256")
        start = perf_counter()
        response = call(port, "v1/chat/completions", {"model": server["model_alias"], **load(packet), **options})
        elapsed = round(1000 * (perf_counter() - start))
        raw = {"question": task, "mode": mode, "packet_sha256": digest, "elapsed_ms": elapsed, "response": response}
        dump(out / f"{task}-{mode}.raw.json", raw)
        records["trials"].append(raw)
        print(task, mode, response["usage"]["prompt_tokens"], flush=True)
    dump(out / "campaign.json", records)
    result = score(packets, records["trials"])
    dump(out / "scores.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--port", type=int, default=19334)
    args = parser.parse_args()
    run(args.packets, args.out, port=args.port)


if __name__ == "__main__":
    main()
