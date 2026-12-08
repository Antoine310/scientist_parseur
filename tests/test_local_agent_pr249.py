"""Reconcile the frozen pilot receipts without rerunning inference."""
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from scripts.run_agent_pilot_pr246 import PILOT, VARIANTS, load, score
from scripts.run_local_agent_pr249 import MODEL_SHA256, MODEL

RUN = Path(__file__).resolve().parents[1] / "benchmarks" / "runs" / "local-agent-pr249"


def test_reconcile_local_agent_receipts():
    receipt = load(RUN / "receipt.json")
    parameters = receipt["parameters"]
    digest = sha256(json.dumps(parameters, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert parameters["weights_sha256"] == MODEL_SHA256
    assert receipt["parameters_sha256"] == digest
    assert receipt["packets"]["question_manifest_sha256"] == file_sha(PILOT)
    assert sorted(receipt["execution_order"]) == sorted(VARIANTS)
    submitted = {}
    for mode in VARIANTS:
        completion = load(RUN / f"{mode}-completion.json")["response"]
        answer = load(RUN / f"{mode}.json")
        item, = completion["choices"]
        assert item["finish_reason"] == "stop"
        assert completion["usage"]["prompt_tokens_details"]["cached_tokens"] == 0
        assert answer["input_tokens"] == completion["usage"]["prompt_tokens"]
        assert answer["output_tokens"] == completion["usage"]["completion_tokens"]
        assert answer["model"] == MODEL and answer["parameters_sha256"] == digest
        assert answer["answers"] == json.loads(item["message"]["content"])
        submitted[mode] = answer
    assert score(load(PILOT)["questions"], receipt["packets"], submitted) == load(RUN / "scores.json")
