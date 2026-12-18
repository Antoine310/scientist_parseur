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
