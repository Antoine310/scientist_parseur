import pytest

from rtlprep.operator_lookup import encode
from rtlprep.path_budget import PathBudget, rollout


class Characters:
    @staticmethod
    def encode_ordinary(text):
        return text


class Graph:
    def __init__(self, total=16, truncated=False):
        self.total = total
        self.truncated = truncated

    def query(self, name, limit, offset, conditions, presentation):
        assert name == "p" and conditions and presentation == "auto"
        end = min(offset+limit, self.total)
        return dict(paths=[str(i)+"x"*70 for i in range(offset, end)],
                    next_offset=end if end < self.total else None, truncated=self.truncated,
                    page_status="more" if end < self.total else "end")


def run(cap):
    q = dict(name="p", tokens=cap)
    spent = 0
    values = []
    for r in rollout(PathBudget(Graph(), Characters()), q):
        spent += len(encode(dict(request=q)))+len(encode(r))
        assert spent <= cap
        if "page" in r:
            values.extend(r["page"]["paths"])
        if r["stop"] == "more":
            q = dict(resume=r["resume"])
    assert values == [str(i)+"x"*70 for i in range(len(values))]
    return r, len(values), spent


def test_cumulative_including_last_refusal():
    for cap in range(128, 2100, 13):
        reply, n, spent = run(cap)
        assert (reply["stop"] == "end") == (n == 16)
    assert run(128)[0] == dict(stop="budget", offset=0)
    assert 0 < run(600)[1] < 7
    assert run(5000)[1] == 16
    assert run(5000)[2] > 1000


def test_one_use_and_replacement():
    session = PathBudget(Graph(), Characters())
    start = dict(name="p", tokens=5000)
    x = session.call(start)["resume"]
    y = session.call(dict(resume=x))["resume"]
    with pytest.raises(ValueError, match="stale"):
        session.call(dict(resume=x))
    z = session.call(start)["resume"]
    for bad in [dict(resume=y), dict(resume=True), dict(resume=z, tokens=7000)]:
        with pytest.raises(ValueError, match="stale"):
            session.call(bad)
    assert session.call(dict(resume=z))["stop"] == "more"


def test_invalid_requests_and_graph_limit():
    s = PathBudget(Graph(1, True), Characters())
    for bad in [dict(tokens=True), dict(tokens=127), dict(tokens=1000001), dict(tokens=200, offset=1)]:
        with pytest.raises(ValueError):
            s.call(dict(name="p", **bad))
    with pytest.raises(ValueError, match="exceed"):
        s.call(dict(name="x"*200, tokens=128))
    assert s.call(dict(name="p", tokens=1000))["stop"] == "truncated"
