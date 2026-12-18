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
