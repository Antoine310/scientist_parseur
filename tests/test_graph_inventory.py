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
