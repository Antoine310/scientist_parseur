import pytest
from scripts.graph_inventory import declarations, inventory


def test_inventory_does_not_execute_or_infer_support():
    data = b'raise RuntimeError()\nclass EdgeKind:\n    A = "a"\nclass Edge:\n    src: str\n'
    assert declarations(data) == {"EdgeKind": {"a": 3}, "Edge": {"src": 5}}
    with pytest.raises(ValueError):
        declarations(b'class NodeKind:\n A="a"\n B="a"')


def test_pin_before_parse(tmp_path):
    p = tmp_path/"src/hdl_kgraph"
    p.mkdir(parents=True)
    (p/"schema.py").write_text("!")
    with pytest.raises(ValueError, match="drift"):
        inventory(tmp_path)


def test_multiedges_and_foreign_endpoint():
    from scripts.export_graph_panel import validate
    from scripts.parent_panel import manifest

    kg = dict(nodes=[["a", dict(kind="signal")]], edges=[], errors={})
    meta = dict(source_fingerprint="x", top="fabric")
    row = dict(files=manifest(0), kgraph=kg,
               rtlprep=dict(index=meta, graph=dict(meta, nodes=["q"], edges=[])))
    edge = dict(confidence=0.8, kind="reads")
    kg["edges"] = [["a", "a", i, edge] for i in (0, 1)]
    assert validate(row, 0)["relations"]["reads"] == 2
    with pytest.raises(ValueError, match="profile"):
        validate(row, 1)
    for extra in [["a", "a", 0, edge], ["a", "b", 2, edge]]:
        kg["edges"][1] = extra
        with pytest.raises(ValueError, match="edge identity"):
            validate(row, 0)


def test_sites_are_not_parent_counts():
    from scripts.compare_graph_facts import reference, diff
    syntax = reference(0, False)
    active = reference(0, True)
    assert len(syntax["sites"]) == 12 and len(active["sites"]) == 11
    assert len(syntax["ports"]) == 16 and len(active["ports"]) == 14
    assert diff(active["sites"], syntax["sites"])["missing"] == [("selector", "chosen", "marker")]
    assert diff(syntax["sites"], reference(1, True)["sites"])["added"] == [
        ("selector", "pass", "bypass")]


def test_wrong_direction_and_duplicate_identity():
    from scripts.compare_graph_facts import diff, kg, rtl
    rows = [dict(module="m", path="m", parent=None, ports=[dict(name="d", direction="Out")])]
    data, _ = rtl(dict(instances=rows))
    mismatch = diff(data["ports"], {("m", "d", "input")})
    assert mismatch == dict(common=[], added=[("m", "d", "output")], missing=[("m", "d", "input")])
    with pytest.raises(ValueError):
        rtl(dict(instances=rows*2))
    with pytest.raises(ValueError):
        kg(dict(nodes=[(k, dict(kind="module", name="m")) for k in ("a", "b")], edges=[]))
