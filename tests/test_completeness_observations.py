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


def phases():
    for trial in range(32):
        q = trial >> 4
        old = 0x34 | q
        early, late, first, second = [int(x) for x in f"{trial & 15:04b}"]
        for phase, (clk, reset) in enumerate(((0, 1), (1, 1), (0, 1), (0, 0), (0, 1))):
            if clk:
                if early:
                    q = first
                if late:
                    q = second
            if not reset:
                q = 0
            new = clk * 64 + reset * 32 + 2 * (trial % 16) + q
            yield f"NBA_PHASE {trial} {phase} {old:02x} {new:02x}\n".encode()
            old = new


def test_event_oracle_separates_controls_and_records_mutated_q():
    from scripts.qualify_events import samples_and_oracle
    trace = b"".join(phases())
    samples, pairs = samples_and_oracle(trace)
    assert len(samples) == 160 and set(pairs) == {1, 3}
    for phase in pairs:
        assert [n for n, _, _ in pairs[phase]] == list(range(phase, 160, 5))
        assert all(a == b for _, a, b in pairs[phase])
    mutated = trace.replace(b"0 1 20 60", b"0 1 20 61").replace(b"0 2 60 20", b"0 2 61 21").replace(
        b"0 3 20 00", b"0 3 21 00")
    _, changed = samples_and_oracle(mutated)
    assert [row for row in changed[1] if row[1] != row[2]] == [(1, 0, 1)]
    assert changed[3] == pairs[3]


@pytest.mark.parametrize("old,new,reason", [
    (b"0 1 20 60", b"0 1 20 40", "coincident"),
    (b"0 1 20 60", b"0 1 20 62", "controls"),
    (b"0 1 20 60", b"0 1 21 60", "discontinuity"),
    (b"0 1 20 60", b"0 0 20 60", "order"),
    (b"0 2 60 20", b"0 2 60 21", "outside"),
])
def test_event_oracle_refuses_bad_phase(old, new, reason):
    from scripts.qualify_events import samples_and_oracle
    with pytest.raises(ValueError, match=reason):
        samples_and_oracle(b"".join(phases()).replace(old, new, 1))
    with pytest.raises(ValueError, match="incomplete"):
        samples_and_oracle(b"".join(list(phases())[:-1]))


def test_polarity_requires_fixed_other_pins():
    from rtlprep.completeness_observations import polarity_pairs
    unpaired = polarity_pairs([(0, 1), (3, 0)], 0)
    assert unpaired["matched_pairs"] == 0 and unpaired["unpaired"] == 2
    cj = polarity_pairs([(0xa001 | i << 2, 0) for i in range(2048)], 15)
    assert cj["mismatches"]["zero"] == cj["mismatches"]["complement"] == cj["matched_pairs"] == 0
    assert polarity_pairs([(0, 1), (1, 0)], 0)["changed_pairs"] == 1
    assert polarity_pairs([(0, 1), (1, 1)], 0)["changed_pairs"] == 0
    for bad in ([], [(1, 1), (1, 1)], [(1, 2)], [(True, 1)]):
        with pytest.raises(ValueError):
            polarity_pairs(bad, 0)
