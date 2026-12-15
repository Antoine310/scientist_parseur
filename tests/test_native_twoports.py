import pytest
from rtlprep.native_twoports import compose


def test_siblings():
    ids = dict(configuration_id="c", population_sha256="p")
    first = dict(instance="a", parent="p", direction="Out", slot=1, status="paired",
                 source=["a", 3], sink=["p", 8], writers=[0], readers=[5])
    second = dict(instance="b", parent="p", direction="In", slot=1, status="paired",
                  source=["p", 8], sink=["b", 3], writers=[1], readers=[2, 4])
    other = dict(second, parent="q", slot=3, source=["q", 8])
    ports = dict(ids, items=[first, second, dict(second, slot=2, source=["p", 9]), other,
                             dict(instance="x", slot=1, status="excluded")])
    graph = dict(ids, items={"p": dict(targets=[[5, 9]], reads=[[5, [8]]])})
    result = compose(ports, graph)
    assert [(r["first"], r["second"], r["via"]) for r in result["items"]] == [(0, 1, None), (0, 2, 5)]
    assert result["totals"]["endpoint_pairs"] == 4
    with pytest.raises(ValueError):
        compose(ports, dict(graph, configuration_id="wrong"))
    with pytest.raises(ValueError):
        compose(dict(ports, items=[first, first]), graph)
