from copy import deepcopy

import pytest

from rtlprep.agent_campaign import CONDITIONS, aggregate, schedule


def panel():
    cases = [
        {"id": "q", "expected": 4, "kind": "integer", "stratum": "shared_rtl",
         "citations": {mode: ["rtl"] for mode in CONDITIONS}},
        {"id": "r", "expected": True, "kind": "boolean", "stratum": "archived_result",
         "citations": {"raw": [], "indexed": [], "mcp": ["proof"]}},
        {"id": "u", "expected": None, "kind": "integer", "stratum": "unanswerable",
         "citations": {mode: [] for mode in CONDITIONS}},
    ]
    spec = {"cases": cases, "repetitions": 2, "input_token_cap": 100, "output_token_cap": 20}
    rows = [
        {"case": case["id"], "repeat": repeat, "condition": mode, "model": "fixture",
         "config_sha256": "a"*64, "packet_sha256": "b"*64,
         "status": "completed", "answer": case["expected"], "citations": case["citations"][mode],
         "input_tokens": 40, "output_tokens": 5}
        for case in cases for repeat in range(2) for mode in CONDITIONS
    ]
    return spec, rows


def test_paired_grid_separates_retrieval_reasoning_and_missing_runs():
    spec, rows = panel()
    rows[0]["answer"] = 1
    rows[5]["status"] = "truncated"
    rows[7]["answer"] = 1
    rows[-1]["answer"] = 22
    score = aggregate(spec, rows)["strata"]
    assert score["shared_rtl"]["pairs"] == 2
    assert score["shared_rtl"]["exact_transitions"]["raw_to_mcp"] == {
        "both_correct": 0, "both_other": 0, "gained": 1, "lost": 1,
    }
    assert score["shared_rtl"]["conditions"]["mcp"]["incomplete"] == 1
    assert score["archived_result"]["conditions"]["indexed"]["invalid_type"] == 1
    assert score["archived_result"]["conditions"]["mcp"]["supported_exact"] == 2
    assert score["unanswerable"]["conditions"]["mcp"]["unsupported_answer"] == 1
    assert score["unanswerable"]["conditions"]["raw"]["abstained"] == 2


def test_six_orders_and_strict_paired_denominators():
    assert len({tuple(row["conditions"]) for row in schedule(6)}) == 6
    spec, rows = panel()
    with pytest.raises(ValueError, match="incomplete paired grid"):
        aggregate(spec, rows[:-1])
    with pytest.raises(ValueError, match="duplicate paired row"):
        aggregate(spec, rows + rows[:1])
    changed = deepcopy(rows)
    changed[-1]["model"] = "other"
    with pytest.raises(ValueError, match="exactly one model"):
        aggregate(spec, changed)
    changed[-1]["output_tokens"] = 21
    with pytest.raises(ValueError, match="token cap exceeded"):
        aggregate(spec, changed)
