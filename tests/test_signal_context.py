from hashlib import sha256

import pytest

from rtlprep import signal_context as sc


@pytest.fixture
def reports(tmp_path):
    raw = b"if (en) a = 1; else a = p;\n"
    (tmp_path/"t.sv").write_bytes(raw)
    ports, crossings, delivery, chains, branches, scopes = data = [
        dict(schema=s, configuration_id="test", population_sha256="b"*64, items={})
        for s in sc.INPUTS]
    port = dict(instance="t.u", parent="t", slot=0, direction="In", port="p", source=[0, 1, 1])
    ports["items"] = [dict(port, signal="t.sig"),
                      dict(port, instance="t.v", refusal="no_expression", source=None),
                      dict(port, instance="t.w", signal="t.sig")]
    link = {k: port[k] for k in ("instance", "slot", "parent", "direction")}
    crossings.update(items=[
        dict(link, source=["t", 1], sink=["t.u", 2], writers=[3], readers=[4], status="paired"),
        dict(link, instance="t.v", reason="no_expression", status="excluded"),
        dict(link, instance="t.w", status="unknown_endpoint")],
        totals=dict(paired=1, pairs=1, excluded=1, unknown_endpoint=1))
    span = [[0, 1, 1], [0, 1, 7]]
    write = dict(status="physical", family="assignment", span=span)
    delivery.update(files=["t.sv"], checksums={"t.sv": sha256(raw).hexdigest()},
                    items=[dict(write, instance="t", slot=3), dict(write, instance="t.u", slot=4)])
    chains["items"] = {"t": dict(targets=[[3, 1]], reads=[], guards=[], disagreements=[]),
                       "t.u": dict(targets=[], reads=[[4, [2]]], guards=[[4, 7, "no"]], disagreements=[])}
    branches["items"]["t.u"] = [dict(slot=7, predicate=span, no=[4], status="matched")]
    return data


def open_view(root, data):
    path = root/"snapshot.json"
    raw = sc.encode(data)
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="untrusted"):
        sc.SignalContext(path, "0"*64)
    return sc.SignalContext(path, sha256(raw).hexdigest())


def test_else_and_pages(tmp_path, reports):
    view = open_view(tmp_path, sc.build(tmp_path, *reports))
    summary = view.query("p", "port", limit=1)
    assert summary["status"] == "ambiguous" and summary["known"] == 3
    assert summary["items"][0]["reader_count"] == 1 and not summary["facts"]
    page = view.query("p", "port", offset=summary["next_offset"])
    refused, unknown = page["items"]
    assert refused["refusal"] == "no_expression" and refused["status"] == "excluded"
    assert unknown["status"] == "unknown_endpoint" and "reader_count" not in unknown
    assert page["next_offset"] is None
    assert view.query("sig")["status"] == "ambiguous"
    assert view.query("t.sig", instance="t.u")["status"] == "matched"
    assert view.query("SIG")["status"] == "not_in_view"
    fact = view.query("sig", instance="t.u", detail=True)["facts"]["t.u"]["4"]
    guard, = fact["guards"]
    assert guard["arm"] == "no" and guard["lines"] == ["if (en) a = 1; else a = p;"]
    guard.clear()
    assert view.query("sig", detail=True)["facts"]["t.u"]["4"]["guards"][0]["arm"] == "no"


def test_budget_and_bounds(tmp_path, reports, monkeypatch):
    snapshot = sc.build(tmp_path, *reports)
    snapshot["facts"]["t.u"]["4"]["guards"][0]["lines"] = ["x"*5000]
    view = open_view(tmp_path, snapshot)
    monkeypatch.setattr(sc, "MAX_REPLY", 2000)
    page = view.query("sig", detail=True)
    assert page["page_status"] == "budget" and page["next_offset"] is None
    assert page["known"] == 2 and page["returned"] == 0
    assert view.query("sig")["returned"] == 2
    for args in (dict(offset=3), dict(limit=True), dict(limit=51), dict(detail=1), dict(kind="path")):
        with pytest.raises(ValueError):
            view.query("sig", **args)


@pytest.mark.parametrize("reason", ["schema mismatch", "population mismatch", "crossing drift",
                                    "endpoint path", "changed raw source", "invalid arm"])
def test_reject_drift(tmp_path, reports, reason):
    ports, crossings, delivery, chains, branches, scopes = reports
    if reason == "schema mismatch":
        scopes["schema"] = "other"
    elif reason == "population mismatch":
        chains["population_sha256"] = "a"*64
    elif reason == "crossing drift":
        crossings["items"][0]["writers"].clear()
    elif reason == "endpoint path":
        crossings["items"][0]["sink"][0] = "t.v"
    elif reason == "changed raw source":
        (tmp_path/"t.sv").write_bytes(b"")
    else:
        branches["items"]["t.u"][0]["no"] = []
    with pytest.raises(ValueError, match=reason):
        sc.build(tmp_path, *reports)
