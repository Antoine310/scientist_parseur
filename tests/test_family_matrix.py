import json

import pytest

from rtlprep.completeness import measure
from rtlprep.completeness_observations import attach
from rtlprep.completeness_reference import digest
from rtlprep.family_matrix import matrix, summarize


def observation():
    config = {"top": "test"}
    instance = dict(kind="Instance", name="test", body=dict(name="test", kind="InstanceBody", members=[]))
    ast = dict(design=dict(kind="Root", members=[instance]))
    report, _ = measure(ast, "test", digest(config), str)
    report.update(configuration=config, configuration_id=digest(config), status="passed", ast_sha256=digest(ast))
    row = report["items"][0]
    return attach(report, row["id"], configuration_id=digest(config), family="instance",
                  path=row["ast_path"], property_name="example", premises=["binary"],
                  trace=b"0", tool="fixture", bench_sha256="b"*64, comparisons=[(0, 0, 1)])


def test_matrix_preserves_counterexamples_and_separates_profiles(tmp_path):
    report = observation()
    table = summarize(report)["families"]["instance"]["joint_counts"]
    assert sum(c["observed_counterexample"] for c in table.values()) == 1
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="duplicate configuration"):
        matrix([path, path])


@pytest.mark.parametrize("key", ["occurrence_id", "trace_sha256", "configuration_id", "discrepancies",
                                  "reference_population_sha256", "premises"])
def test_matrix_rejects_bad_evidence(key):
    report = observation()
    report["items"][0]["semantic_fidelity"]["evidence"][0][key] = ""
    with pytest.raises(ValueError):
        summarize(report)


def test_matrix_recounts_population():
    report = observation()
    report["families"]["instance"]["observed"] += 1
    with pytest.raises(ValueError, match="disposition mismatch"):
        summarize(report)
    report["items"].clear()
    with pytest.raises(ValueError, match="population"):
        summarize(report)
