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


def test_paired_second_pass_and_rotation():
    from scripts.measure_consultation import latencies
    samples = [dict(queried_kib=10, queries=[
        dict(code=(turn+i) % 6, repeat=i//6, elapsed_ns=i+turn) for i in range(12)])
        for turn in range(6)]
    assert latencies(samples) == dict(first_ns=2.5, second_ns=8.5, queried_kib=10)
    samples[2]["queries"][1]["code"] = 0
    with pytest.raises(ValueError, match="order"):
        latencies(samples)


def test_amortization_pairs_by_question_and_keeps_losses():
    from scripts.measure_consultation import amortize
    samples = [dict(queried_kib=1, build_ns=10+i, queries=[
        dict(repeat=j//6, code=(i+j) % 6, elapsed_ns=i if j == 0 else 100)
        for j in range(12)]) for i in range(6)]
    model = amortize(samples)
    assert model["1"]["medians"]["saved_ns"] == 0
    assert model["2"]["trials"][5] == dict(fresh_ns=30, retained_ns=120, saved_ns=-90)
    assert model["6"]["medians"]["fresh_ns"] == 90
