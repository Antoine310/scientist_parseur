"""Reproduce the scores and compare the pinned recipe of the archived pilot."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.oracle_evidence_representation import parse_json
from scripts.prepare_opentitan_arbiter_tasks import FORMATS, questions
from scripts.run_opentitan_arbiter_model import SEED
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS, response_format
from scripts.score_opentitan_arbiter_tasks import INPUT_CAP, OUTPUT_CAP, score


def check(packets, campaign):
    require(campaign["scope"] == "public_opentitan_development_run", "campaign scope")
    require(calibration()["3b"]["qualified"]
            and campaign["calibration_sha256"] == file_sha(RUN / "calibration-3b.json")
            and campaign["packet_receipt_sha256"] == file_sha(packets / "receipt.json"),
            "OpenTitan calibration and packet identity")
    configuration = {
        "model": MODEL, "revision": REVISION, "weights_sha256": WEIGHTS, "runtime": RUNTIME,
        "context": 8192, "input_token_cap": INPUT_CAP,
        "options": {"temperature": 0.0, "seed": SEED, "max_tokens": OUTPUT_CAP,
                    "cache_prompt": False, "response_format": response_format("integer")},
    }
    encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode()
    require(encoded == json.dumps(campaign["configuration"], sort_keys=True, separators=(",", ":")).encode()
            and sha256(encoded).hexdigest() == campaign["parameters_sha256"], "OpenTitan configuration")
    expected = [[q["id"], mode] for q in questions() for mode in FORMATS]
    random.Random(SEED).shuffle(expected)
    trials = campaign["trials"]
    require(campaign["order"] == expected == [[r["question"], r["mode"]] for r in trials], "OpenTitan trial order")
    return score(packets, trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packets", "campaign", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    require(args.campaign.stat().st_size <= 1024 * 1024, "recorded trial byte budget")
    result = check(args.packets, parse_json(args.campaign.read_bytes()))
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
