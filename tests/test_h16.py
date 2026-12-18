import json

from scripts.h13_expression import truth
from scripts.h16_audit import BASE, anchors


def records():
    return json.loads((BASE.parent/"h16/results.json").read_bytes())


def test_direct_only():
    p = [1, 7, 2]
    doc = dict(files={"1": "S"}, items=[dict(source=None), dict(source=p)],
               facts={"m": {"a": dict(span=[p, [1, 8, 1]], guards=[],
                                       timing={"span": [p, [1, 50, 1]]})}},
               decisions={"m": {"b": dict(tests={"0": dict(at=[1, 12, 1])})}})
    assert anchors(doc) == {"S:7", "S:8", "S:12"}


def test_only_new_arm():
    rows = records()
    assert [(r["i"], r["arm"]) for r in rows] == [(i, "F") for i in range(12)]
    assert len({r["raw_sha256"] for r in rows}) == 12
    for r in rows:
        assert r["status"] == "response"
        assert 0 < r["input_tokens"] <= 20000
        assert 0 <= r["reasoning_tokens"] <= r["output_tokens"] <= 2048
        assert r["cost_nusd"] == 1000*r["input_tokens"] + 5000*r["output_tokens"]
    assert [sum(r[k] for r in rows) for k in (
        "input_tokens", "output_tokens", "reasoning_tokens", "cost_nusd"
    )] == [213568, 6150, 5148, 244318000]
    assert truth(rows[11]["answer"]["facts"][0]) == [0, 0, 1, 0]


def test_distinguish_omission_and_anchor():
    hits = json.loads((BASE.parent/"h14/anchors.json").read_bytes())
    rows = records()
    omissions = []
    for r, available in zip(rows, hits, strict=True):
        assert len(r["marks"]) == len(r["evidence"]) == 3
        assert set(r["marks"]) <= set("CEU")
        assert r["complete"] == (r["marks"] == "CCC")
        assert r["exact"] == (r["complete"] and all(r["evidence"]))
        assert r["supported"] == sum(c == "C" and e for c, e in zip(r["marks"], r["evidence"]))
        for mark, cited, hit in zip(r["marks"], r["evidence"], available, strict=True):
            assert not cited or hit
            if mark == "U":
                omissions.append(hit)
    assert (len(omissions), sum(omissions)) == (17, 7)
    assert sum(r["marks"].count("C") for r in rows) == 19
    assert sum(r["supported"] for r in rows) == 18
    assert [r["i"] for r in rows if r["exact"]] == [2, 3]
