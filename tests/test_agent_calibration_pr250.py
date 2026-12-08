from copy import deepcopy
from pathlib import Path

from rtlprep.census_query import file_sha
from scripts.run_agent_calibration_pr250 import SPEC, load, prompt, summarize


def test_reconcile_calibration_receipt_and_typed_failure():
    spec = load(SPEC)
    path = Path(__file__).resolve().parents[1] / "benchmarks/runs/agent-calibration-pr250.json"
    raw = load(path)
    assert raw["spec_sha256"] == file_sha(SPEC)
    assert summarize(spec, raw["completions"]) == raw["result"]
    assert raw["result"]["exact"] == 3
    assert raw["result"]["unknown_errors"] == 1
    assert not raw["result"]["qualified"]

    changed = deepcopy(raw["completions"])
    changed["literal_true"]["choices"][0]["message"]["content"] = '{"answer":1}'
    assert summarize(spec, changed)["cases"]["literal_true"]["status"] == "invalid_type"
    changed["literal_unknown"]["choices"][0]["finish_reason"] = "length"
    assert summarize(spec, changed)["cases"]["literal_unknown"]["status"] == "incomplete"
    assert not summarize(spec, changed)["cases"]["literal_unknown"]["exact"]
    assert set(prompt(c) for c in spec["cases"]) == set(prompt(dict(c, expected="redacted")) for c in spec["cases"])
