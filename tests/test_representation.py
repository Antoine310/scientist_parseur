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


@pytest.mark.parametrize("mode", ["R2", "R3", "R4", "R5", "R6", "R9"])
def test_verify(mode):
    from rtlprep.port_reader import verify
    from rtlprep.representation import digest

    doc = project("p", [ROW, dict(ROW, port="z", signal=None, refusal="open")])
    wire = render(doc, mode)
    assert verify(mode, wire, digest(doc)) == doc
    with pytest.raises(ValueError):
        verify(mode, wire.replace(b'"open"', b'"missing"'), digest(doc))
    with pytest.raises(ValueError):
        verify(mode, wire, digest(dict(doc, scope="other")))


def test_refuse_negative_and_summary():
    from rtlprep.port_reader import verify
    from rtlprep.representation import digest

    doc = project("p", [ROW])
    for mode, old, new in [("R9", b'"ports":1', b'"ports":2'), ("R6", b'[[0,', b'[[-2,')]:
        with pytest.raises(ValueError):
            verify(mode, render(doc, mode).replace(old, new), digest(doc))


def test_budget_and_refusal():
    from scripts.price_port_views import measure

    class Bytes:
        encode_ordinary = staticmethod(str.encode)

    doc = project("p", [ROW, dict(ROW, port="a", signal=None, refusal="open")])
    limit = len(render(project("p", doc["records"][:1]), "R2"))
    priced = measure(Bytes(), doc, "R2", limit)
    assert priced["delivered"] == priced["omitted"] == priced["refused"] == 1
    assert measure(Bytes(), doc, "R2", limit-1)["sent"] is None


def test_absent_locator_is_not_a_binding():
    with pytest.raises(ValueError):
        project("p", [dict(ROW, source=None)])
    row = dict(ROW, source=None, excerpt=None, signal=None, refusal="no_expression")
    assert project("p", [row])["records"] == [row]


def test_cross_receipt():
    from scripts.price_cpu_ports import reconcile

    ref = dict(configuration_id="c", population_sha256="p", items=[{k: v for k, v in ROW.items() if k != "refusal"}])
    for change in (dict(port="other"), dict(status="excluded"), dict(direction="In")):
        row = dict(ROW, status="neither")
        row.update(change)
        with pytest.raises(ValueError):
            reconcile(dict(ref, items=[row]), ref)


def test_repeated_path_local_names():
    from rtlprep.port_reader import verify
    from rtlprep.representation import digest

    rows = [dict(ROW, instance=f"top.g[{i}].child", parent="top",
                 excerpt=None, source=None, signal=None, refusal="no_expression")
            for i in range(3)]
    doc = project("rv", rows)
    for mode in ("R2", "R3", "R4", "R5", "R6", "R9"):
        assert verify(mode, render(doc, mode), digest(doc))["records"] == rows


def test_reject_false_budget_gains():
    from scripts.port_balance import validate

    item = dict(count=3, refused=2)
    receipt = dict(delivered=2, omitted=1, refused=1, sent=dict(tokens=1800),
                   full=dict(tokens=2500))
    validate(item, receipt)
    for change in (dict(refused=0), dict(omitted=0), dict(sent=dict(tokens=2049)),
                   dict(full=dict(tokens=2048))):
        with pytest.raises(ValueError):
            validate(item, dict(receipt, **change))
