from copy import deepcopy
import json

import pytest

from rtlprep import compact_paths as cp


def page():
    name = "cpu.pipeline.unit"
    site = [name, 8]
    step = dict(kind="assignment", alternatives=[dict(site=[name, 7], opposite_if=[1])])
    path = dict(ports=[[name, 2], [name, 3]], via=[site], conditions=dict(steps=[step], feasible="unknown"))
    return dict(status="ambiguous", files={"1": "a.sv"}, checksums={"a.sv": "test"},
                ports=[dict(instance=name, parent="cpu.pipeline", slot=2, producer_symbol=[name, 4]),
                       dict(instance=name, parent="cpu.pipeline", slot=3, consumer_symbol=[name, 5])],
                facts={name: {"8": dict(instance=name, slot=8, rhs=["x y", "λ"])}},
                paths=[path, deepcopy(path)], next_offset=8, truncated=True)


def test_self_contained():
    raw = page()
    before = cp.encode(raw)
    packed = cp.compact(raw)
    assert cp.encode(raw) == before
    assert len(packed["links"]) == 1
    assert packed["paths"][0]["links"] == [0]
    assert cp.encode(cp.expand(json.loads(cp.encode(packed)))) == before
    assert cp.encode(cp.expand(cp.compact(cp.expand(packed)))) == before


def test_empty_and_refusal():
    raw = page()
    raw.update(ports=[dict(instance="child", parent="root", slot=3, refusal="complex")],
               facts={}, paths=[dict(ports=[["child", 3]], via=[])])
    assert cp.expand(cp.compact(raw)) == raw
    raw.update(ports=[], paths=[], status="not_in_view")
    assert cp.present(raw, "auto") == raw
    assert cp.expand(cp.compact(raw)) == raw


@pytest.mark.parametrize("bad", [-1, True, 2, "1"])
def test_indices(bad):
    packed = cp.compact(page())
    packed["paths"][0]["ports"][0] = bad
    with pytest.raises(ValueError, match="invalid reference"):
        cp.expand(packed)


def test_invalid_metadata():
    packed = cp.compact(page())
    packed["instances"].append("unused")
    with pytest.raises(ValueError, match="noncanonical"):
        cp.expand(packed)
    packed = cp.compact(page())
    packed["paths"][0]["links"] = []
    with pytest.raises(ValueError, match="path length"):
        cp.expand(packed)
    with pytest.raises(ValueError, match="invalid presentation"):
        cp.present(page(), "other")


def test_budget(monkeypatch):
    raw = dict(files={}, checksums={}, paths=[], ports=[], facts={})
    monkeypatch.setattr(cp, "MAX_REPLY", len(cp.encode(raw)))
    assert cp.present(raw, "auto") == raw
    with pytest.raises(ValueError, match="budget"):
        cp.present(raw, "compact")
