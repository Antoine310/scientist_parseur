import json

import pytest

from scripts.h12_oracle import BASE, oracle, score


def test_pairs():
    cases = json.loads((BASE/"scenarios.json").read_bytes())
    assert len(cases) == len({tuple(seq) for _, seq in cases}) == 12
    assert sum(len(seq) for _, seq in cases) == 48
    for (_, a), (_, b) in zip(cases[::2], cases[1::2]):
        assert len(a) == len(b) and oracle(a)[0] != oracle(b)[0]


def test_score():
    seq = ["CEXD"]
    key = dict(trace=[[1, 0, 1, 1, 258, 2048, 0]], refs=[1395, 721, 411, 435])
    def grade():
        return score(json.dumps(key).encode(), seq)
    assert grade()["exact"]
    key["refs"].reverse()
    assert grade()["trace"] and not grade()["exact"]
    key["trace"][0][0] = True
    assert not grade()["valid"]
    assert not score(b"{}", seq)["exact"]
    with pytest.raises(ValueError):
        oracle(["MU"])


def test_process_expansion():
    from scripts.h12_messages import expand
    lines = ["", "  always_comb begin", "    if (p) begin", "      q = d;",
             "    end", "  end", "", "  assign a = b;"]
    assert expand(lines, [4]) == set(range(2, 7))
    assert expand(lines, [8]) == {6, 7, 8}
    with pytest.raises(ValueError):
        expand(lines[:5], [4])


def test_receipt_rejects_lost_anchors_and_forged_lines():
    from scripts.h12_verify import check_text
    files = {"m.sv": ["one", "two"]}
    refs = [("m.sv", 2)]
    assert check_text("m.sv\n2 two", files, refs) == 1
    for bad in ("1 one", "0 two", "2 other", "2 two\n2 two", "3 three", "two"):
        with pytest.raises(ValueError):
            check_text("m.sv\n"+bad, files, refs)


def test_public_metrics():
    def read(name):
        return json.loads((BASE/f"{name}.json").read_bytes())

    rows = read("results")
    assert len(rows) == len(read("plan")) == 48
    assert rows[:4] == read("pilot")
    for j, r in enumerate(rows):
        assert r["i"] == j//4
        assert r["arm"] == "ABCD"[(j+j//4)%4]
        assert r["exact"] == (r["trace"] and r["citations"])
        assert r["trace"] == (r["cycles"] == len(read("scenarios")[r["i"]][1]))
        assert r["trace"] == (r["pc"] and r["speculation"] and r["control"])
        assert 0 < r["input_tokens"] <= 110000
        assert 0 <= r["reasoning_tokens"] <= r["output_tokens"] <= 2048
        assert r["cost_nusd"] == 1000*(r["input_tokens"]+5*r["output_tokens"])
    assert sum(r["cost_nusd"] for r in rows) == 627946000
    for a, total in zip("ABCD", [12, 12, 3, 12]):
        assert sum(r["exact"] for r in rows if r["arm"] == a) == total
