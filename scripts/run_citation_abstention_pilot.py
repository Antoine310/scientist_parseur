"""Run the frozen factorial packets with the calibrated local Qwen model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.prepare_citation_abstention_pilot import SPEC_SHA
from scripts.run_agent_pilot_pr246 import dump, load
from scripts.run_local_agent_pr249 import call
from scripts.run_paired_evidence_model import RUNTIME, WEIGHTS
from scripts.score_citation_abstention_pilot import CONFIGURATION, OPTIONS, order, score


def run(packets, out, *, port):
    require(calibration()["3b"]["qualified"], "model calibration gate")
    server = call(port, "props")
    require(file_sha(Path(server["model_path"])) == WEIGHTS and server["build_info"] == RUNTIME
            and server["total_slots"] == 1 and server["default_generation_settings"]["n_ctx"] == 8192,
            "local calibrated server identity")
    receipt = load(packets / "receipt.json")
    require(receipt["questions_sha256"] == SPEC_SHA, "factorial question identity")
    config = json.dumps(CONFIGURATION, sort_keys=True, separators=(",", ":")).encode()
    trials = []
    campaign = {"scope": "public_citation_abstention_factorial", "configuration": CONFIGURATION,
                "configuration_sha256": sha256(config).hexdigest(),
                "calibration_sha256": file_sha(RUN / "calibration-3b.json"),
                "packet_receipt_sha256": file_sha(packets / "receipt.json"), "order": order(), "trials": trials}
    out.mkdir(parents=True)
    dump(out / "receipt.json", campaign)
    for task, mode in campaign["order"]:
        path = packets / task / f"{mode}.json"
        digest = receipt["questions"][task]["packets"][mode]
        require(file_sha(path) == digest, "trial packet SHA256")
        start = perf_counter()
        response = call(port, "v1/chat/completions", {"model": server["model_alias"], **load(path), **OPTIONS})
        elapsed = round(1000 * (perf_counter() - start))
        raw = {"question": task, "mode": mode, "packet_sha256": digest, "elapsed_ms": elapsed, "response": response}
        dump(out / f"{task}-{mode}.raw.json", raw)
        trials.append(raw)
        print(task, mode, response["usage"]["prompt_tokens"], flush=True)
    dump(out / "campaign.json", campaign)
    dump(out / "scores.json", score(packets, campaign))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19334)
    args = parser.parse_args()
    run(args.packets, args.out, port=args.port)


if __name__ == "__main__":
    main()
