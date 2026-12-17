from types import SimpleNamespace
import pytest

from scripts.measure_consultation import inventory, summarize


def test_reverse_arcs_preserve_multiplicity():
    graph = SimpleNamespace(rows={"a": {}, "b": {}}, forward={"a": [("b", None)]},
                            backward={"b": [("a", None)]})
    assert inventory(graph)["links"] == 1
    graph.forward["a"].append(("b", None))
    with pytest.raises(ValueError, match="asymmetric"):
        inventory(graph)


def test_refuse_drift_and_bad_clock():
    rows = [dict(identity="x", sample=dict(turn=i, load_ns=i, graph_ns=1, build_ns=i+1,
                                          before_kib=1, built_kib=1)) for i in range(6)]
    assert summarize(rows)["medians"]["build_ns"] == 3.5
    with pytest.raises(ValueError, match="turns"):
        summarize(rows[:-1])
    rows[2]["identity"] = "y"
    with pytest.raises(ValueError, match="drift"):
        summarize(rows)
    rows[2]["identity"] = "x"
    rows[0]["sample"]["load_ns"] = -1
    with pytest.raises(ValueError, match="clock"):
        summarize(rows)
