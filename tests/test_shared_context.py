from copy import deepcopy

import pytest

from rtlprep.shared_context import compact, expand
from rtlprep.operator_lookup import encode


def sample():
    common = dict(configuration_id="a"*64, population_sha256="b"*64, snapshot_sha256="c"*64)
    row = dict(common, schema="s", scope="local", status="local_paths", instance="u",
               paths=[dict(ordered=[3, 5], last=5)])
    return dict(paths=[dict(common, status="partial")], controls=[], outputs=[],
                decisions=[dict(row, slot=k) for k in (3, 5, 3)])


def test_order_duplicates_and_independence():
    original = sample()
    copy = deepcopy(original)
    packed = compact(original)
    assert packed["groups"]["decisions"]["rows"][0]["slots"] == [3, 5, 3]
    rebuilt = expand(packed)
    assert encode(rebuilt) == encode(original) == encode(copy)
    rebuilt["decisions"][0]["paths"].clear()
    assert rebuilt["decisions"][1]["paths"] and expand(packed) == copy == original


@pytest.mark.parametrize("change", [dict(instance="other"), dict(status="refused"),
                                     dict(paths=[dict(ordered=[5, 3], last=3)]),
                                     dict(paths=[dict(ordered=[3, 5], last=True)])])
def test_distinct_decisions(change):
    source = sample()
    source["decisions"][1].update(change)
    data = compact(source)
    assert len(data["groups"]["decisions"]["rows"]) == 3
    assert encode(expand(data)) == encode(source)


@pytest.mark.parametrize("field", ["population_sha256", "snapshot_sha256", "configuration_id"])
def test_mixed(field):
    source = sample()
    source["paths"][0][field] = "d"*64
    with pytest.raises(ValueError):
        compact(source)


@pytest.mark.parametrize("mutation", ["collision", "reorder", "bool", "digest", "legend", "empty"])
def test_corrupt(mutation):
    data = compact(sample())
    group = data["groups"]["decisions"]
    record = group["rows"][0]
    if mutation == "collision":
        record["page"]["scope"] = "local"
    if mutation == "reorder":
        record["slots"] = [5, 3, 3]
    if mutation == "bool":
        record["slots"][0] = True
    if mutation == "empty":
        record["slots"] = []
    if mutation in ("digest", "legend"):
        data[mutation] = "x"
    with pytest.raises(ValueError):
        expand(data)


def test_refusals_and_partial_metadata():
    source = sample()
    source["decisions"] = [dict(row, status="not_in_view") for row in source["decisions"]]
    source["controls"] = [dict(source["paths"][0], known=v) for v in (True, 1, None)]
    data = compact(source)
    assert "known" not in data["groups"]["controls"]["common"]
    assert encode(expand(data)) == encode(source)


def test_tiny_bundle_can_grow():
    source = sample()
    source["decisions"] = []
    assert len(encode(compact(source))) > len(encode(source))


def test_size_boundary(monkeypatch):
    source = sample()
    data = compact(source)
    monkeypatch.setattr("rtlprep.shared_context.MAX_REPLY", 12)
    with pytest.raises(ValueError):
        compact(source)
    with pytest.raises(ValueError):
        expand(data)
