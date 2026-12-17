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
