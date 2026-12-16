from collections import Counter

import pytest

from scripts import run_rq3_numbered as run


def test_order_balanced_by_question_and_variant():
    keys = run.order()
    assert len(set(keys)) == len(keys) == 32
    for first, last in zip(keys[::2], keys[1::2]):
        assert first[:-1] == last[:-1] and {first[-1], last[-1]} == {"N", "P"}
    for index in (slice(0, 4), 5):
        counts = Counter((k[index], k[-1]) for k in keys[::2])
        assert len(counts) == 8 and set(counts.values()) == {2}


def test_incomplete_trial_never_retried(tmp_path):
    bodies = {"a": {}, "b": {}}
    run.receipt(tmp_path/"profile.json", run.profile(bodies))
    assert run.completed(tmp_path, bodies) == {}
    (tmp_path/"a").mkdir()
    run.receipt(tmp_path/"a/request.json", {})
    with pytest.raises(ValueError, match="uncertain generation"):
        run.completed(tmp_path, bodies)
    with pytest.raises(ValueError, match="profile drift"):
        run.completed(tmp_path, {"b": {}, "a": {}})


def test_refuse_gap(tmp_path):
    bodies = {"a": {}, "b": {}}
    run.receipt(tmp_path/"profile.json", run.profile(bodies))
    (tmp_path/"b").mkdir()
    with pytest.raises(ValueError, match="non-prefix"):
        run.completed(tmp_path, bodies)


def test_paired_results_keep_truncation_and_missing():
    import json
    from scripts.audit_rq3_numbered import evaluate

    ref = dict(value=None, cause="unknown_history", load_trace=None, writes=[], lines=5, evidence=[3])
    records = {}
    for arm in "ANP":
        answer = dict(value=None, cause="unknown_history", load_trace=None, writes=[],
                      citations=[3, 10] if arm == "A" else [3])
        choice = dict(finish_reason="length" if arm == "P" else "stop",
                      message=dict(content=json.dumps(answer)))
        response = dict(choices=[choice], id=arm, usage=dict(completion_tokens=10))
        records["w4-1-D-"+arm] = dict(response=response, token_count=12, latency_ns=100)
    refs = {("w4-1", "D"): ref}
    report = evaluate(records, refs)
    assert report["conditions"]["A"]["outside_file"] == 1
    assert report["conditions"]["N"]["justified_abstentions"] == 1
    assert report["conditions"]["P"]["statuses"] == {"budget_exceeded": 1}
    assert report["paired"]["AN"]["joint"] == {"N": 1}
    assert report["paired"]["AN"]["answer_exact"] == {"AN": 1}
    assert report["paired"]["NP"]["answer_exact"] == {"N": 1}
    records["w4-1-D-P"]["response"]["id"] = "A"
    with pytest.raises(ValueError, match="duplicate response"):
        evaluate(records, refs)
    records.pop("w4-1-D-P")
    with pytest.raises(ValueError, match="trial set"):
        evaluate(records, refs)


def test_long_trace_is_a_schema_failure_even_with_right_value():
    from scripts.score_rq3_pilot import grade

    raw = '{"cause":"load","value":5,"writes":[],"citations":[1],"load_trace":[1,2,3,4]}'
    assert grade(raw, {"value": 5}) == {"status": "invalid_schema"}
