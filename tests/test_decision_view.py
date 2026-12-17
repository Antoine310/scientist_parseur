from copy import deepcopy

import pytest

from rtlprep.decision_view import DecisionView


def example():
    return dict(schema="parameter_flow_v1", identity_policy="exact_semantic_address",
                counts=dict(truncated=False, partial_processes=0, unresolved_target_assignments=0),
                qualification="local", caveat="syntax", items=[
                    dict(target="t.q", coverage="partial", reason="unknown", paths=[])])


def make(flow=None, profile="p", checksum="a"):
    return DecisionView(flow or example(), profile, {"t.sv": checksum*64})


def test_refusal_with_detail_and_snapshot_isolation():
    flow = example()
    view = make(flow)
    flow["items"].clear()
    response = view.overview("t.q")
    assert response["summary"]["status"] == "unsupported"
    ref = response["detail_ref"]
    result = view.detail("t.q", ref)
    assert result["items"] == example()["items"]
    result["items"].clear()
    assert view.detail("t.q", ref)["items"] == example()["items"]
    assert view.overview("t.absent")["detail_ref"] is None


def test_foreign_references_and_multiple_writers():
    view = make()
    ref = view.overview("t.q")["detail_ref"]
    flow = example()
    flow["items"].append(deepcopy(flow["items"][0]))
    multi = make(flow)
    overview = multi.overview("t.q")
    assert overview["summary"]["status"] == "multiple_writers"
    assert len(multi.detail("t.q", overview["detail_ref"])["items"]) == 2
    for other, target in [(multi, "t.q"), (view, "t.x"), (make(profile="other"), "t.q"),
                          (make(checksum="b"), "t.q")]:
        with pytest.raises(ValueError, match="foreign"):
            other.detail(target, ref)


@pytest.mark.parametrize("target", [None, "", " ", "x"*1025])
def test_bad_target(target):
    with pytest.raises(ValueError):
        make().overview(target)


def test_authorized_sources_and_bad_anchors():
    from hashlib import sha256
    from rtlprep.decision_view import SourceView

    data = "é\r\n".encode()
    pins = {"t": sha256(data).hexdigest()}
    for files in [{}, {"t": b"x"}, {"t": data, "other": data}]:
        with pytest.raises(ValueError):
            SourceView(example(), "p", pins, files)
    for label, n in [("t", 1), ("../t", 1), ("t", True), ("t", 2), ("t", -1)]:
        flow = example()
        flow["items"][0]["source"] = dict(file=label, line=n)
        view = SourceView(flow, "p", pins, {"t": data})
        result = view.sources("t.q", view.overview("t.q")["detail_ref"])
        if label == "t" and type(n) is int and n == 1:
            assert result["lines"][0]["text"] == "é"
        else:
            assert result["refused"] and not result["lines"]


def test_budget_and_cursor_binding():
    from rtlprep.decision_view import read
    from rtlprep.operator_lookup import encode

    v = make()
    size = len(encode(read(v, "t.q")))
    short = read(v, "t.q", max_bytes=size-1)
    assert short["stop"] == "budget" and not short["rows"]
    cursor = short["cursor"]
    assert read(v, "t.q", cursor=cursor, max_bytes=size) == read(v, "t.q")
    for args in [dict(cursor=""), dict(cursor=cursor+"0"), dict(cursor="1"+cursor[1:]),
                 dict(cursor=cursor, stage="detail", ref=v.overview("t.q")["detail_ref"]),
                 dict(max_bytes=1), dict(max_bytes=True), dict(stage="other")]:
        with pytest.raises(ValueError):
            read(v, "t.q", **args)
    with pytest.raises(ValueError):
        read(make(profile="x"), "t.q", cursor=cursor)
    with pytest.raises(ValueError):
        read(v, "t.z", cursor=cursor)


def test_endpoint_selection_only_uses_visible_path_ends():
    from scripts.check_decision_costs import endpoints

    page = dict(ports=[dict(instance="a", slot=1, port="x"), dict(instance="b", slot=2, port="y")],
                paths=[dict(ports=[["a", 1], ["b", 2]])])
    assert endpoints([]) == []
    assert endpoints([page, page]) == [dict(instance="b", name="y", kind="port", detail=True)]
    page["ports"].pop()
    with pytest.raises(KeyError):
        endpoints([page])


def test_pinned_server_inputs(tmp_path):
    from hashlib import sha256
    import json
    from rtlprep.decision_mcp import load

    raw = tmp_path/"source"
    raw.write_bytes(b"rtl")
    report = tmp_path/"report"
    report.write_text(json.dumps({"p": dict(flow=example(), rtl_sha256=sha256(b"rtl").hexdigest())}))
    digest = sha256(report.read_bytes()).hexdigest()
    assert load(report, digest, "p", "t", raw).overview("t.q")["detail_ref"]
    raw.write_bytes(b"changed")
    with pytest.raises(ValueError, match="source digest"):
        load(report, digest, "p", "t", raw)
    report.write_bytes(b"changed")
    with pytest.raises(ValueError, match="report drift"):
        load(report, digest, "p", "t", raw)
