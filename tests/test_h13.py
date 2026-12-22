import json

from scripts.h13_score import BASE, allowed, citations, parse, rubric


def test_frozen():
    questions = json.loads((BASE/"questions.json").read_bytes())
    plan = json.loads((BASE/"plan.json").read_bytes())
    assert len(questions) == len(rubric()) == 12
    assert {q[0] for q in questions} == {f"Q{i}" for i in range(1,10)}
    assert all(len(t) == 3 and all(t) for t in rubric())
    assert len({r["sha"] for r in plan}) == len(plan) == 48
    for j, r in enumerate(plan):
        assert (r["i"], r["a"]) == (j//4, "ABCD"[(j+j//4)%4])


def test_visibility():
    a = parse(b'{"facts":["a","b",null],"refs":["I:2","S:1",null]}')
    assert citations(a, [allowed("I1-2"), allowed("S1"), allowed("O1")], {"I:2"}) == [True, False, False]
    assert parse(b'{"facts":[],"refs":[]}') is None
    assert parse(b'{}') is None
    assert not any(citations(None, rubric()[0], set()))


def test_expression():
    import pytest
    from scripts.h13_expression import truth

    for expr in ("v && !e", "v & (~e)", "!(!v || e)", "v&~e"):
        assert truth(expr) == [0, 0, 1, 0]
    assert truth("v && e") != [0, 0, 1, 0]
    for expr in ("v; end", "v &&", "v e", "(v", "v ^~ e", "x", "v\n//"):
        with pytest.raises(ValueError):
            truth(expr)


def test_public_record():
    from scripts.h13_expression import truth
    rows = json.loads((BASE/"results.json").read_bytes())
    assert len(rows) == 48
    for j, r in enumerate(rows):
        assert r["arm"] == "ABCD"[(j+j//4)%4] and r["i"] == j//4
        assert r["status"] == "response"
        assert len(r["marks"]) == len(r["evidence"]) == 3 and set(r["marks"]) <= set("CEU")
        assert r["complete"] == (r["marks"] == "CCC")
        assert r["exact"] == (r["complete"] and all(r["evidence"]))
        assert r["supported"] == sum(x == "C" and hit for x, hit in zip(r["marks"], r["evidence"]))
        assert r["cost_nusd"] == 1000*(r["input_tokens"] + 5*r["output_tokens"])
        assert 0 < r["input_tokens"] <= 110000
        assert 0 <= r["reasoning_tokens"] <= r["output_tokens"] <= 2048
        if r["i"] == 11 and r["answer"]["facts"][0] is not None:
            assert truth(r["answer"]["facts"][0]) == [0, 0, 1, 0]
    assert sum(r["cost_nusd"] for r in rows) == 597043000
    for a, total in zip("ABCD", (12, 12, 1, 11)):
        assert sum(r["exact"] for r in rows if r["arm"] == a) == total
