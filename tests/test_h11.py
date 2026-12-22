import json

from scripts.h11_score import grade


def test_strict():
    key = dict(ports=["a", "b"], values=[1], citations=["f:1", "f:2", "g:3"])
    def check(**kw):
        return grade(json.dumps(dict(key, **kw)).encode(), key)
    assert check()["exact"]
    assert check(citations=key["citations"][::-1])["exact"]
    assert not check(values=[True])["valid"]
    assert not check(ports=["b", "a"])["functional"]
    assert not check(citations=["f:1"]*3)["valid"]
    assert check(citations=[])["functional"] and not check(citations=[])["exact"]
    assert not grade(b"bad", key)["exact"]


def test_lexical():
    from scripts.h11_search import numbered, search

    files = {"a": [".q_o (wire_a),", ".p_i(wire_a)", ".q_o(wire_ab)"],
             "b": ["// q_o = x;", "if (q_o == 3)", "q_o <= y;", "end"]}
    keep = search(files, "wire_a")
    assert keep == {"a": {1, 2}, "b": {3}}
    assert "4 end" in numbered(files, keep, 2)
    assert "4 end" not in numbered(files, keep, 0)
    assert not search(files, "missing")


def test_crossing_fails_closed():
    import pytest
    from rtlprep.net_context import crossing

    a = dict(parent="t", signal="t.n", instance="t.a", direction="Out",
             consumer_symbol=["t", 3], writers=[["t.a", 1]])
    b = dict(parent="t", signal="t.n", instance="t.b", direction="In",
             producer_symbol=["t", 3])
    assert crossing(dict(items=[a, b]), "t", "n", "b") == (a, b)
    for items in ([a], [a, a, b], [a, dict(b, producer_symbol=["t", 4])],
                  [dict(a, writers=[]), b]):
        with pytest.raises(ValueError):
            crossing(dict(items=items), "t", "n", "b")


def test_messages_are_isolated(monkeypatch, tmp_path):
    import scripts.h11_messages as m
    path = tmp_path/"questions.json"
    path.write_text(json.dumps([["x", "u", "one"], ["y", "v", "two"]]))
    monkeypatch.setattr(m, "QUESTIONS", path)
    monkeypatch.setattr(m, "context", lambda *args: ({"f": {2}}, {"f": {1, 2}}, "edge"))
    rows = list(m.messages({"f": ["if (p)", ".z_o(x)", ".z_o(y)", "last"]}, {}))
    assert "".join(r[1] for r in rows) == "ABCDBCDA"
    for i, a, msg, _ in rows:
        assert ("Net x," in msg) == (i == 0)
        assert ("edge" in msg) == (a == "D")
        assert ("if (p)" in msg) == (a != "C")


def test_published_receipts_and_denominators():
    from scripts.h11_score import BASE

    def load(name):
        return json.loads((BASE/f"{name}.json").read_bytes())

    rows = load("results")
    assert rows[:4] == load("pilot")
    assert len(rows) == len(load("plan")) == 48
    assert len({p["sha"] for p in load("plan")}) == 48
    assert len(load("questions")) == len(load("oracle")) == 12
    for j, (row, plan) in enumerate(zip(rows, load("plan"))):
        i = j//4
        assert row["i"] == plan["i"] == i
        assert row["arm"] == plan["a"] == "ABCD"[(i+j)%4]
        assert row["functional"] == (row["value"] and row["mechanism"])
        assert row["exact"] == (row["functional"] and row["citations"])
        assert 0 < row["input_tokens"] <= 110000
        assert 0 <= row["reasoning_tokens"] <= row["output_tokens"] <= 1024
        assert row["cost_nusd"] == 1000*(row["input_tokens"] + 5*row["output_tokens"])
    for arm, expected in zip("ABCD", (12, 9, 10, 11)):
        assert sum(r["exact"] for r in rows if r["arm"] == arm) == expected
    assert sum(r["cost_nusd"] for r in rows) == 600289000
