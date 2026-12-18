import json

import pytest

from rtlprep.representation import project, render


ROW = dict(instance="top.a", parent="top", port="q", direction="Out",
           signal="x", selection=None, refusal=None, source=["a.sv", 1, None],
           excerpt='\t"é"\n|')


def test_canonical():
    other = dict(ROW, port="d", signal=None, refusal="expression")
    doc = project("p", [ROW, other])
    assert json.loads(render(doc, "R2")) == project("p", [other, ROW])
    with pytest.raises(ValueError):
        render(doc, "unknown")
    with pytest.raises(ValueError):
        project("p", [ROW, ROW])


@pytest.mark.parametrize("change", [dict(signal=None), dict(refusal="x"),
                                    dict(source=["f", 0, None]), dict(direction="?")])
def test_bad_row(change):
    with pytest.raises(ValueError):
        project("p", [dict(ROW, **change)])


def test_column_identity():
    doc = project("p", [ROW, dict(ROW, port="z", selection="[0]")])
    version, scope, columns = json.loads(render(doc, "R3"))
    assert (version, scope) == ("ports/1", "p")
    assert columns["selection"] == [[None, "[0]"], [0, 1]]
    assert columns["source"] == [[ROW["source"]], [0, 0]]


def test_escaped_separators():
    doc = project("p", [ROW])
    table = render(doc, "R4").splitlines()
    assert len(table) == 3 and len(table[-1].split(b"\t")) == len(ROW)
    assert len(render(doc, "R5").split(b"\n\n")[1].splitlines()) == len(ROW)


def test_relation_is_not_flow():
    doc = project("p", [ROW, dict(ROW, port="d", signal=None, refusal="open")])
    graph = json.loads(render(doc, "R6"))
    assert graph["nodes"] == ["top", "top.a"]
    assert [e[:2] for e in graph["parent_child_ports"]] == [[0, 1], [0, 1]]
    hybrid = json.loads(render(doc, "R9"))
    assert hybrid["summary"] == {"instances": 1, "ports": 2, "refused": 1}
    assert hybrid["rtl"] == [ROW["excerpt"]]
