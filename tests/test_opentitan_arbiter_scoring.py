from hashlib import sha256
import json

import pytest

from scripts.prepare_opentitan_arbiter_tasks import FORMATS, SPEC_SHA, questions
from scripts.score_opentitan_arbiter_tasks import ANSWERS, evaluate_citations, score


def test_citation_requires_visible_lines_and_every_support_interval():
    want = {"ranges": [["prim_arbiter_ppc.sv", 93, 98], ["prim_leading_one_ppc.sv", 22, 38]]}
    context = {"visible_lines": {"rtl": {"prim_arbiter_ppc.sv": [93, 98, 102], "prim_leading_one_ppc.sv": [25]}}}
    assert evaluate_citations(["prim_arbiter_ppc.sv:93", "prim_leading_one_ppc.sv:25"], want, "rtl", context) == (True, True)
    assert evaluate_citations(["prim_arbiter_ppc.sv:98"], want, "rtl", context) == (True, False)
    assert evaluate_citations(["prim_arbiter_ppc.sv:97"], want, "rtl", context) == (False, False)
    assert evaluate_citations(["prim_arbiter_ppc.sv:102", "prim_leading_one_ppc.sv:25"], want, "rtl", context) == (True, False)


@pytest.fixture
def campaign(tmp_path):
    gold = json.loads(ANSWERS.read_bytes())["answers"]
    receipt = {"questions_sha256": SPEC_SHA, "packets": {}, "visible_lines": {"rtl": {}, "search": {}},
               "evidence_ids": [ident for item in gold.values() for ident in item["evidence"]["ids"]]}
    records = []
    for q in questions():
        key = q["id"]
        receipt["packets"][key] = {}
        (tmp_path / key).mkdir()
        for mode in FORMATS:
            want = gold[key]["evidence" if mode == "evidence" else "rtl"]
            citations = want.get("ids", [])
            if "ranges" in want:
                citations = [f"{file}:{a}" for file, a, _ in want["ranges"]]
                for file, a, _ in want["ranges"]:
                    receipt["visible_lines"][mode].setdefault(file, []).append(a)
            payload = (key + ":" + mode).encode()
            (tmp_path / key / f"{mode}.json").write_bytes(payload)
            pin = sha256(payload).hexdigest()
            receipt["packets"][key][mode] = pin
            answer = {"answer": want["answer"], "citations": citations}
            records.append({
                "question": key, "mode": mode, "packet_sha256": pin, "elapsed_ms": 12,
                "response": {"usage": {"prompt_tokens": 88, "completion_tokens": 7,
                                       "prompt_tokens_details": {"cached_tokens": 0}},
                             "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]},
            })
    (tmp_path / "receipt.json").write_text(json.dumps(receipt))
    return tmp_path, records


def test_score_uses_condition_specific_oracles_and_keeps_bad_abstention(campaign):
    out, records = campaign
    results = score(out, records)
    for mode in FORMATS:
        assert results["conditions"][mode]["common"]["fully_supported"] == 4
    unknown = next(r for r in records if r["question"] == "inactive_payload" and r["mode"] == "evidence")
    unknown["response"]["choices"][0]["message"]["content"] = '{"answer":0,"citations":[]}'
    revised = score(out, records)
    row = revised["tasks"]["inactive_payload"]["evidence"]
    assert row["unsupported_answer"] and not row["exact"]


def test_score_refuses_cached_inputs(campaign):
    out, records = campaign
    records[0]["response"]["usage"]["prompt_tokens_details"]["cached_tokens"] = 1
    with pytest.raises(ValueError, match="observed token budget"):
        score(out, records)
