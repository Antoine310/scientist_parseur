from copy import deepcopy

import pytest

from scripts.run_agent_pilot_pr246 import PILOT, VARIANTS, load, packets, score


def test_paired_packets_have_identical_questions_and_equal_caps():
    spec = load(PILOT)
    case = packets(spec, "raw", "index", "evidence", seed=17, input_tokens=100, output_tokens=20)
    first, second, third = (case[mode] for mode in VARIANTS)
    assert first["questions"] == second["questions"] == third["questions"]
    assert all(set(q) == {"id", "question"} for q in first["questions"])
    assert all(p["input_token_cap"] == 100 and p["output_token_cap"] == 20 for p in case.values())
    assert [p["evidence"] for p in (first, second, third)] == [
        ["raw"], ["raw", "index"], ["raw", "index", "evidence"],
    ]


def controls():
    questions = load(PILOT)["questions"]
    receipt = {"input_token_cap": 100, "output_token_cap": 20,
               "packets": {mode: str(i) * 64 for i, mode in enumerate(VARIANTS)}}
    runs = {
        mode: {
            "model": "synthetic-control", "parameters_sha256": "a" * 64,
            "packet_sha256": receipt["packets"][mode], "input_tokens": 70, "output_tokens": 10,
            "answers": {q["id"]: {"answer": q["expected"], "citations": q["citations"][:1]}
                        for q in questions},
        } for mode in VARIANTS
    }
    return questions, receipt, runs


def test_separates_exactness_citations_abstention_and_overclaim():
    questions, receipt, runs = controls()
    runs["raw"]["answers"]["q1"]["citations"] = ["rtl:core/compressed_decoder.sv:94-105"]
    runs["raw"]["answers"]["q5"]["answer"] = True
    runs["indexed"]["answers"]["q6"]["answer"] = 0
    runs["indexed"]["answers"]["q7"]["citations"] = ["index:decoder-ports"]
    runs["mcp"]["answers"]["q4"]["answer"] = 0  # bool and int must remain distinct
    results = score(questions, receipt, runs)
    assert results["raw"]["questions"]["q1"]["verifiably_cited"]
    assert results["raw"]["questions"]["q3"] == {
        "exact": True, "abstained": False, "controlled_abstention": False,
        "verifiably_cited": False, "causal_overclaim": False,
    }
    assert results["raw"]["questions"]["q5"]["causal_overclaim"]
    assert results["raw"]["questions"]["q6"]["controlled_abstention"]
    assert not results["indexed"]["questions"]["q6"]["controlled_abstention"]
    assert results["indexed"]["questions"]["q7"]["verifiably_cited"]
    assert not results["mcp"]["questions"]["q4"]["exact"]
    assert not results["mcp"]["questions"]["q4"]["verifiably_cited"]


@pytest.mark.parametrize(("key", "value", "message"), [
    ("model", "different", "same model revision"),
    ("packet_sha256", "9" * 64, "packet provenance"),
    ("input_tokens", 101, "token budget"),
    ("output_tokens", True, "token budget"),
])
def test_rejects_noncomparable_submissions(key, value, message):
    questions, receipt, runs = controls()
    invalid = deepcopy(runs)
    invalid["indexed"][key] = value
    with pytest.raises(ValueError, match=message):
        score(questions, receipt, invalid)
