import json

import pytest

from scripts.run_heldout_rtl_view_pilot import score_output


def response(answer, citations, *, cached=0, finish="stop"):
    return {"choices": [{"finish_reason": finish,
                         "message": {"content": json.dumps({"answer": answer, "citations": citations})}}],
            "usage": {"prompt_tokens": 25, "completion_tokens": 5,
                      "prompt_tokens_details": {"cached_tokens": cached}}}


def test_exact_value_citation_validity_and_support_are_separate():
    goal = {"answer": 1, "support": [["P:123"], ["P:124", "P:125"]]}
    task = {"kind": "integer"}
    visible = ["P:123", "P:124", "P:126"]
    correct = score_output(response(1, ["P:123", "P:124"]), task, goal, visible, True)
    assert correct["exact"] and correct["exact_and_supported"]
    for citations in (["P:123", "P:126"], ["P:123", "P:125"], ["P:123", "P:123", "P:124"]):
        row = score_output(response(1, citations), task, goal, visible, True)
        assert row["exact"] and not row["exact_and_supported"]
    assert score_output(response(True, ["P:123", "P:124"]), task, goal, visible, True)["status"] == "invalid"


def test_abstention_on_valid_refusal_and_conclusion_without_a_view():
    task = {"kind": "boolean"}
    known = {"answer": False, "support": [["C:155"]]}
    withheld = score_output(response(None, []), task, known, [], False)
    assert withheld["abstained"] and not withheld["exact"]
    guess = score_output(response(False, []), task, known, [], False)
    assert guess["exact"] and guess["assertion_on_refusal"] and not guess["exact_and_supported"]
    unknown = {"answer": None, "support": []}
    assert score_output(response(None, []), task, unknown, [], True)["exact"]
    assert score_output(response(True, []), task, unknown, [], True)["unsupported_answer"]


def test_cache_and_truncation_are_observable():
    task = {"kind": "integer"}
    goal = {"answer": None, "support": []}
    with pytest.raises(ValueError, match="cache"):
        score_output(response(None, [], cached=1), task, goal, [], True)
    incomplete = score_output(response(None, [], finish="length"), task, goal, [], True)
    assert incomplete["status"] == "incomplete" and not incomplete["exact"]
