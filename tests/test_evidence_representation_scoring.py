import json

import pytest

from scripts.prepare_evidence_representation_tasks import FORMATS, prepare, questions
from scripts.run_evidence_representation_pilot import pilot
from scripts.score_evidence_representation_tasks import ANSWERS, score


@pytest.fixture
def campaign(tmp_path):
    pilot(tmp_path / "contexts")
    out = tmp_path / "packets"
    receipt = prepare(tmp_path / "contexts", out)
    gold = json.loads(ANSWERS.read_bytes())["answers"]
    runs = [
        {"question": key, "format": mode, "packet_sha256": receipt["questions"][key]["packets"][mode]["sha256"],
         "status": "completed", **gold[key], "input_tokens": 400, "output_tokens": 20, "elapsed_ms": 10}
        for q in questions() for key in [q["id"]] for mode in FORMATS
    ]
    return out, {"schema_version": 1, "campaign": {"model": "fixture", "revision": "test",
                 "parameters_sha256": "1" * 64, "input_token_cap": 1024, "output_token_cap": 64}, "runs": runs}


def test_paired_score_separates_composition_citations_and_abstention(campaign):
    out, submission = campaign
    for row in submission["runs"]:
        if (row["question"], row["format"]) == ("three_core_agreement", "grouped_json"):
            row["answer"] = 1
        if (row["question"], row["format"]) == ("ibex_word_difference", "grouped_json"):
            row["citations"] = row["citations"][:1]
        if (row["question"], row["format"]) == ("cv32_retirement_cycle", "grouped_json"):
            row["answer"] = 19
        if (row["question"], row["format"]) == ("encoder_zero_payload", "grouped_text"):
            row.update(status="timed_out", input_tokens=None, output_tokens=None)
    result = score(out, submission)
    composition = result["conditions"]["grouped_json"]["composition"]
    assert (composition["exact"], composition["exact_citations"], composition["fully_supported"]) == (2, 2, 1)
    assert result["conditions"]["grouped_json"]["insufficient"]["unsupported_answer"] == 1
    assert result["paired_vs_flat"]["grouped_json"] == {"better": 0, "same": 5, "worse": 3}
    assert result["questions"]["encoder_zero_payload"]["grouped_text"]["exact"] is False


@pytest.mark.parametrize(("field", "value", "error"), [
    ("packet_sha256", "0" * 64, "packet SHA256"),
    ("input_tokens", 1025, "token budget"),
    ("question", "unknown", "run identity"),
])
def test_bad_submission_is_refused(campaign, field, value, error):
    out, submission = campaign
    submission["runs"][0][field] = value
    with pytest.raises(ValueError, match=error):
        score(out, submission)
