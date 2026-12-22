from hashlib import sha256

import pytest

from rtlprep import port_paths as pp
from rtlprep.signal_context import DECISIONS, SignalContext


@pytest.fixture
def view(tmp_path):
    base = dict(parent="t", instance="t.u", source=[0, 1, 1], signal="t.s", status="paired")
    sites = [["t.u", 7], ["t.u", 8]]
    rows = [
        dict(base, direction="In", port="p", slot=1, producer_symbol=["t", 1],
             consumer_symbol=["t.u", 2], writers=[], readers=sites),
        dict(base, direction="Out", port="q", slot=2, producer_symbol=["t.u", 3],
             consumer_symbol=["t", 1], writers=sites, readers=[]),
        dict(base, direction="In", port="p", slot=3, instance="t.v", signal="t.other.s",
             producer_symbol=["t", 4], consumer_symbol=["t.v", 2], writers=[], readers=[]),
        dict(instance="t.v", slot=4, port="z", status="excluded", refusal="complex", source=None)]
    facts = {str(i): dict(instance="t.u", slot=i, family="assignment", status="physical",
                          span=[[0, i, 1], [0, i, 8]], guards=[]) for i in [7, 8]}
    raw = pp.encode(dict(schema=DECISIONS, configuration_id="test", population_sha256="p",
                         files=["t.sv"], checksums={"t.sv": "x"}, items=rows, facts={"t.u": facts}))
    path = tmp_path/"graph.json"
    path.write_bytes(raw)
    return SignalContext(path, sha256(raw).hexdigest())


def test_parallel_sites_cycle_and_paging(view):
    graph = pp.PortPaths(view)
    first = graph.query("p", "port", "t.u", limit=1)
    assert first["enumerated"] == 3 and first["paths"][0]["extensions"] == 2
    page = graph.query("p", "port", "t.u", offset=first["next_offset"])
    assert [r["via"] for r in page["paths"]] == [[["t.u", 7]], [["t.u", 8]]]
    assert all(r["blocked_returns"] == 1 and r["extensions"] == 0 for r in page["paths"])
    reverse = graph.query("q", "port", direction="upstream", offset=1)
    assert [r["ports"] for r in reverse["paths"]] == [r["ports"] for r in page["paths"]]
    page["facts"]["t.u"]["7"].clear()
    assert graph.query("p", "port", "t.u")["facts"]["t.u"]["7"]["slot"] == 7


def test_homonyms_exclusions_and_unknown(view):
    graph = pp.PortPaths(view)
    assert graph.query("s")["status"] == graph.query("p", "port")["status"] == "ambiguous"
    assert graph.query("p", "port", "t.v")["enumerated"] == 1
    assert graph.query("t.s")["seeds"] == 2
    assert graph.query("z", "port")["ports"][0]["refusal"] == "complex"
    assert graph.query("absent")["status"] == "not_in_view"
    assert graph.query("q", "port", depth=2)["paths"][1]["via"] == [None]


def test_bounds(view, monkeypatch):
    graph = pp.PortPaths(view)
    for args in (dict(depth=True), dict(depth=9), dict(offset=30), dict(direction="both"), dict(limit=0)):
        with pytest.raises(ValueError):
            graph.query("s", **args)
    monkeypatch.setattr(pp, "MAX_PATHS", 2)
    result = graph.query("p", "port", "t.u")
    assert result["truncated"] and result["enumerated"] == 2
    monkeypatch.setattr(pp, "MAX_REPLY", len(pp.encode(graph.query("p", "port", "t.u", limit=1)))-1)
    page = graph.query("p", "port", "t.u", limit=1)
    assert page["page_status"] == "budget" and not page["paths"] and page["next_offset"] is None


@pytest.mark.parametrize("reason", ["duplicate port", "direction", "site instance", "site identity"])
def test_drift(view, reason):
    row = view.data["items"][0]
    if reason == "duplicate port":
        view.data["items"].append(row)
    elif reason == "direction":
        row["direction"] = "Out"
    elif reason == "site instance":
        row["readers"][0][0] = "t.v"
    else:
        view.data["facts"]["t.u"]["7"]["slot"] = 8
    with pytest.raises(ValueError, match=reason):
        pp.PortPaths(view)
