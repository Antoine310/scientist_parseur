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
