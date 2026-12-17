import json
import pytest

from scripts.check_rq3_halt import check
from scripts.rq3_halt import anchors, estimate, packet, question, sources
from scripts.score_rq3_halt import grade, KEY


def test_six_levels_and_variants():
    questions = [question(i, j) for i in range(1, 7) for j in (0, 1)]
    assert len(set(questions)) == len(KEY) == 12
    assert KEY["6a"][0] == [0, None] and KEY["6b"][0] == [0, 512]
    with pytest.raises(ValueError):
        question(7, 0)


def test_same_question_and_clipping():
    files = {"T": ["a", "b", "c", "d"]}
    f, v, r = [packet(files, {("T", 1)}, "QUESTION_SENTINEL", arm) for arm in "FVR"]
    assert f.startswith(v) and v.startswith(r) and v.endswith("T:3 c") and r.endswith("T:1 a")
    assert all(t.count("QUESTION_SENTINEL") == 1 for t in (f, v, r))
    with pytest.raises(ValueError):
        packet(files, {("T", 0)}, "q", "F")


def test_wrong_population():
    with pytest.raises(ValueError):
        anchors({"configuration_id": "wrong"}, {"configuration_id": "other"})
    with pytest.raises(ValueError):
        sources(None, {"configuration_id": "other"})


def test_independent_scores_and_missing_knowledge():
    p = "T:1410 a\nT:719 b\nT:1161 c\nT:720 d"
    row = dict(answer=["halt_ctrl", "halt_i"], mechanism=["commit_stage_i"],
               citations=["T:719", "T:1161", "T:1410", "T:720"])
    def score(**changes):
        return grade("1a", p, json.dumps(dict(row, **changes)))
    assert score()["joint"]
    assert score(mechanism=[])["answer"] and not score(mechanism=[])["functional"]
    assert score(citations=[])["functional"] and not score(citations=[])["joint"]
    assert not score(citations=row["citations"]+["T:1"])["citations"]
    assert score(citations=["T:719"]*2)["status"] == "invalid_schema"
    assert score(answer=[False])["status"] == "invalid_schema"
    assert grade("1a", p, "{")["status"] == "invalid_json"
    with pytest.raises(ValueError):
        grade("1a", "", json.dumps(row))


def test_incomplete_state_is_not_zero():
    answer, mechanism, evidence = KEY["6a"]
    prompt = "\n".join(s+" code" for s in evidence.split())
    def result(pc):
        return grade("6a", prompt, json.dumps(dict(answer=[0, pc], mechanism=mechanism,
                                                  citations=evidence.split())))
    assert result(None)["joint"] and not result(0)["answer"]
    assert not result(256)["answer"] and not result(260)["answer"]


def test_cost_units_and_bounds():
    rows = [dict(arm=k, input_estimate=1000) for k in "FVR" for _ in range(12)]
    cost = estimate(rows, 256)["R"]
    assert cost["total_per_model"] == 15072
    assert cost["nusd"] == {"gpt-6.2-sol": 54720000, "gpt-6.1-terra": 27360000}
    for size in (-1, 2049):
        with pytest.raises(ValueError):
            estimate(rows, size)
    with pytest.raises(ValueError):
        estimate(rows[1:], 256)


def test_reject_post_edge_instead_of_pre_edge():
    rows = [[0, 1, 1, 260, 0, 260], [1, 0, 1, 256, 1, 256],
            [1, 0, 0, 512, 1, 512], [1, 0, 0, 768, 1, 768],
            [0, 0, 1, 260, 1, 260], [1, 0, 1, 256, 0, 256],
            [0, 0, 1, 260, 0, 260], [0, 0, 1, 260, 0, 260],
            [0, 0, 1, 260, 0, 260], [1, 0, 1, 256, 0, 256],
            [0, 0, 0, 512, 0, 512], [1, 0, 0, 512, 0, 512]]
    check(rows)
    rows[4][5] = 256
    with pytest.raises(AssertionError):
        check(rows)
