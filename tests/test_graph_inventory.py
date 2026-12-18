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
