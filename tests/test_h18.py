"""Public H18 checks. Never open a live transport or require a key."""

from hashlib import sha256

import pytest

from scripts.h18_replay import ARMS, HOME, parse_json, protocol, targets
from scripts.h18_score import score


def results():
    return parse_json((HOME/"results.json").read_bytes())


def test_preflight_questions_and_fixed_arms():
    spec, plan = protocol()
    questions = plan["cases"]
    assert len(questions) == 4
    assert questions[2].replace("0,0,0,1,1", "0,0,0,0,1") == questions[3] != questions[2]
    assert len(plan["items"]) == 16
    assert sum(r["n"] for r in plan["items"]) == 313340
    assert sum(spec["provider_counts"]) == 313312
    assert spec["reservation_nusd"] == 477152000 and spec["budget_nusd"] == 600000000
    old = {(r["i"], r["a"]): r for r in parse_json(
        (HOME.parent/"h13/plan.json").read_bytes())}
    for pos, r in enumerate(plan["items"]):
        i = pos//4
        a = ARMS[(i+pos) % 4]
        assert (r["case"], r["view"]) == (i, a)
        if i < 2 and a in "AB":
            historic = old[[5, 8][i], a]
            assert (r["n"], r["sha"]) == (historic["n"], historic["sha"])
    ranges = targets(spec)
    assert ranges[0][2] == {"S:275"} and ranges[1][1] == {"S:198"}
    assert ranges[2] == ranges[3] and ranges[2][2] == {"O:536", "O:544"}


def test_published_results_and_reconciliation():
    assert sha256((HOME/"results.json").read_bytes()).hexdigest() == (
        "47a55ec9f1e65e306b90cd7407b2c90726990c5866a7ce75a6501535e5a7a45e")
    rows = results()
    report = score(rows)
    assert [report["arms"][a]["joint"] for a in ARMS] == [4, 4, 0, 3]
    assert report["cost_nusd"] == 340_847_000
    assert sum(r["output_tokens"] for r in rows) == 5507
    assert sum(r["reasoning_tokens"] for r in rows) == 3758
    assert sum(a["input_tokens"] for a in report["arms"].values()) == 313312
    assert sum(a["cost_nusd"] for a in report["arms"].values()) == report["cost_nusd"]
    assert report["cost_nusd"] == sum(1000*r["input_tokens"] + 5000*r["output_tokens"] for r in rows)
    for a, summary in report["arms"].items():
        assert sum(summary[k] for k in "CEU") == 12
        assert summary["joint"] == sum(report["joint"][a].values())
        assert summary["total_tokens"] == summary["input_tokens"] + summary["output_tokens"]
        assert summary["correct_cited"] <= min(summary["C"], summary["citations"])


@pytest.mark.parametrize("drift", ["missing", "order", "reasoning", "price", "count", "citation",
                                   "null", "grade", "status", "negative", "cache", "boolean"])
def test_damage_remains_visible(drift):
    rows = results()
    r = next(x for x in rows if x["answer"] is not None)
    if drift == "missing":
        rows.pop()
    elif drift == "order":
        rows[0], rows[1] = rows[1], rows[0]
    elif drift == "reasoning":
        r["reasoning_tokens"] = r["output_tokens"] + 1
    elif drift == "price":
        r["cost_nusd"] += 1
    elif drift == "count":
        r["input_tokens"] += 1
    elif drift == "citation":
        r["evidence"][0] = not r["evidence"][0]
    elif drift == "null":
        r.update(grade="CCC", answer=None)
    elif drift == "grade":
        r["grade"] = "CC"
    elif drift == "status":
        r["status"] = "budget_exceeded"
    elif drift == "negative":
        r["generation_ns"] = -1
    elif drift == "cache":
        r["cached_tokens"] = 1
    else:
        r["output_tokens"] = False
    with pytest.raises(ValueError):
        score(rows)


def test_partial_or_truncated_response_cannot_win_the_pair():
    rows = results()
    r = next(row for row in rows if row["i"] == 2)
    r.update(status="budget_exceeded", answer=None, evidence=[False]*3, grade="UUU")
    report = score(rows)
    assert not report["arms"][r["arm"]]["contrast_joint"]
    assert report["arms"][r["arm"]]["U"] >= 3
