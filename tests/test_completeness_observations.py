import pytest

from rtlprep.completeness_observations import attach
from rtlprep.completeness_reference import digest
from scripts.qualify_value import observations


def qualify(**changes):
    config = {"top": "test"}
    profile = digest(config)
    path, family = "/design/test", "unary_operator"
    key = digest([profile, path, family])
    ref = dict(id=key, ast_path=path, instance_ast_path="/design", ast_kind="UnaryOp",
               family=family, source=None, outside_reason=None)
    row = dict(ref, representation="unassessed", semantic_fidelity={"status": "not_assessed", "evidence": []})
    baseline = dict(schema_version=1, scope="serialized_slang_elaboration_v1", items=[row], configuration=config,
                    configuration_id=profile, reference_status="completed_for_serialized_ast", status="passed",
                    reference_population_sha256=digest([ref]), families={family: {}}, ast_sha256="b" * 64)
    args = dict(configuration_id=profile, family=family, path=path, property_name="p", premises=["binary"],
                trace=b"trace", tool="fixture", bench_sha256="a" * 64, comparisons=[(0, 0, 0)])
    result = attach(baseline, key, **{**args, **changes})
    assert row["semantic_fidelity"]["status"] == "not_assessed"
    assert result["items"][0]["representation"] == "unassessed"
    return result["items"][0]["semantic_fidelity"]


@pytest.mark.parametrize("changes", [dict(configuration_id="other"), dict(path="/design/wrong"),
                                     dict(premises=[]), dict(trace=b""), dict(bench_sha256=None),
                                     dict(comparisons=[]), dict(comparisons=[(0, 1, 1)] * 2),
                                     dict(comparisons=[(0, 0, 2)])])
def test_unqualified_evidence(changes):
    with pytest.raises(ValueError):
        qualify(**changes)


def test_cj_property_mutant_and_incomplete_domain():
    trace = b"".join(b"CVA6JUMP %08x 0000006f 1 0\n" % (0xa001 | n << 2) for n in range(2048))
    assert qualify(comparisons=observations(trace))["status"] == "observed_consistent"
    mutated = trace.replace(b"0000006f", b"000000ef", 1)
    result = qualify(trace=mutated, comparisons=observations(mutated))
    assert result["status"] == "observed_counterexample"
    assert result["evidence"][0]["first_discrepancy"] == {"sample": 0, "observed": 1, "expected": 0}
    for bad in (trace.split(b"\n", 1)[1], trace[:trace.rindex(b"CVA6JUMP")], trace.replace(b"1 0\n", b"0 1\n")):
        with pytest.raises(ValueError):
            observations(bad)
