from hashlib import sha256
import json

import pytest

from rtlprep.census_query import file_sha
from scripts.check_paired_evidence_run import RUN
from scripts.prepare_citation_abstention_pilot import prepare
from scripts.score_citation_abstention_pilot import CONFIGURATION, classify, order, score


def completion(answer, citations):
    return {"choices": [{"finish_reason": "stop",
                         "message": {"content": json.dumps({"answer": answer, "citations": citations})}}],
            "usage": {"prompt_tokens": 70, "completion_tokens": 12, "prompt_tokens_details": {"cached_tokens": 0}}}


def test_citation_presence_does_not_establish_complete_support():
    wanted = {"answer": 17, "citations": ["a", "b"]}
    assert classify(completion(17, ["a", "b"]), wanted, ["a", "b"])["exact_and_supported"]
    for citations in (["a"], ["a", "a", "b"], ["a", "b", "c"]):
        result = classify(completion(17, citations), wanted, ["a", "b"])
        assert result["exact"] and not result["exact_and_supported"]


def test_abstention_has_typed_answer_and_citation_requirements():
    wanted = {"answer": None, "citations": []}
    assert classify(completion(None, []), wanted, ["a"])["exact_and_supported"]
    assert classify(completion(0, ["a"]), wanted, ["a"])["unsupported_answer"]
    assert not classify(completion(None, ["a"]), wanted, ["a"])["exact_and_supported"]
    assert classify(completion(False, []), wanted, ["a"])["status"] == "invalid"


def test_replay_checks_all_four_conditions_and_rejects_bad_tokens(tmp_path):
    packets = tmp_path / "packets"
    receipt = prepare(packets)
    config = json.dumps(CONFIGURATION, sort_keys=True, separators=(",", ":")).encode()
    campaign = {"scope": "public_citation_abstention_factorial", "order": order(),
                "configuration": CONFIGURATION, "configuration_sha256": sha256(config).hexdigest(),
                "calibration_sha256": file_sha(RUN / "calibration-3b.json"),
                "packet_receipt_sha256": file_sha(packets / "receipt.json"),
                "trials": [{"question": q, "mode": m, "elapsed_ms": 10,
                            "packet_sha256": receipt["questions"][q]["packets"][m],
                            "response": completion(None, [])} for q, m in order()]}
    result = score(packets, campaign)
    assert all(r["answerable"]["exact"] == 0 and r["unavailable"]["exact_and_supported"] == 4
               for r in result["conditions"].values())
    campaign["trials"][0]["response"]["usage"]["prompt_tokens_details"]["cached_tokens"] = 1
    with pytest.raises(ValueError, match="token budget"):
        score(packets, campaign)
