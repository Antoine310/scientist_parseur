from copy import deepcopy

import pytest

from rtlprep.path_evidence import inspect_pages


@pytest.fixture
def page():
    header = dict(snapshot_sha256="sha", population_sha256="pop", configuration_id="cfg",
                  files={"0": "t.sv"}, checksums={"t.sv": "hash"})
    ports = [dict(instance="t.m", parent="t", slot=i, port=name, signal="t."+signal, source=[0, i, 1])
             for i, name, signal in [(1, "in_i", "a"), (2, "out_o", "b")]]
    guard = dict(span=[[0, 3, 5], [0, 3, 6]], lines=["if (en)"], arm="yes")
    fact = dict(instance="t.m", slot=5, span=[[0, 4, 1], [0, 4, 9]], lhs=["out_o"],
                operator="=", rhs=["in_i"], guards=[guard], guard_status="if_view_only")
    return dict(header, ports=ports, facts={"t.m": {"5": fact}},
                paths=[dict(ports=[["t.m", 1], ["t.m", 2]], via=[["t.m", 5]])])


def check(page, terminal=None, seq=None):
    ports = {"in": ("t.sv", 1, "in_i", "a"), "out": ("t.sv", 2, "out_o", "b")}
    writes = {"write": ("t.sv", 4, 4, "out_o", "=", (3, "yes"))}
    return inspect_pages([page], ports, writes, [seq or ["in", "write", "out"]],
                         {"t.sv": ["", "", "if (en)", "out_o = in_i;"]}, {"t.sv": "hash"}, terminal)


def test_cooccurrence_is_not_binding(page):
    assert check(page)["complete"]
    page["paths"][0]["via"] = [None]
    result = check(page)
    assert result["missing"] == [] and result["unbound"] == [0] and not result["complete"]


@pytest.mark.parametrize("reason", ["wrong signal", "wrong assignment", "wrong rhs", "wrong guard",
                                    "source drift", "site identity"])
def test_corrupt_witness(page, reason):
    fact = page["facts"]["t.m"]["5"]
    if reason == "wrong signal":
        page["ports"][0]["signal"] = "t.other"
    elif reason == "wrong assignment":
        fact["operator"] = "<="
    elif reason == "wrong rhs":
        fact["rhs"] = ["other"]
    elif reason == "wrong guard":
        fact["guards"][0]["arm"] = "no"
    elif reason == "source drift":
        page["checksums"]["t.sv"] = "other"
    else:
        fact["instance"] = "t.shadow"
    with pytest.raises(ValueError, match=reason):
        check(page)


def test_unresolved_guard(page):
    page["facts"]["t.m"]["5"]["guard_status"] = "unresolved"
    assert check(page)["missing"] == ["write"]


def test_terminal_requires_matching_reader_and_snapshot(page):
    seq = ["in", "write"]
    terminal = deepcopy(page)
    terminal.update(status="matched", known=1, returned=1,
                    items=[dict(page["ports"][0], readers=[["t.m", 5]], writers=[])])
    page.update(facts={}, paths=[dict(ports=[["t.m", 1]], via=[])])
    assert check(page, seq=seq)["missing"] == ["write"]
    assert check(page, terminal, seq)["complete"]
    terminal["items"][0]["readers"] = []
    assert check(page, terminal, seq)["missing"] == ["write"]
    terminal["snapshot_sha256"] = "other"
    with pytest.raises(ValueError, match="foreign terminal"):
        check(page, terminal, seq)
