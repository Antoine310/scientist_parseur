import pytest

from rtlprep.scalar_cones import compose, connect, evaluate


def test_composition_and_polarity_mutant():
    drivers = {}
    connect(drivers, "y", "x", True, "site1")
    connect(drivers, "z", "y", True, "site2")
    cone = compose(drivers, {"x"}, "z")
    assert [evaluate(cone, {"x": i}) for i in (0, 1)] == [0, 1]
    drivers["y"]["inverted"] = False
    assert [evaluate(compose(drivers, {"x"}, "z"), {"x": i}) for i in (0, 1)] == [1, 0]
    with pytest.raises(ValueError, match="unavailable_binary"):
        evaluate(cone, {})
    with pytest.raises(ValueError, match="unresolved"):
        compose(drivers, set(), "z")
    with pytest.raises(ValueError, match="multiple_scalar"):
        connect(drivers, "y", "alternate", False, "collision")
    connect(drivers, "x", "z", False, "cycle")
    with pytest.raises(ValueError, match="cycle"):
        compose(drivers, set(), "z")


def test_invalid_trace_phases():
    from scripts.check_chain_trace import phases
    for line in (b"EDGE 0 0 0 00000 x", b"EDGE 0 1 1 00000 0", b"EDGE 0 0 1 00000 0",
                 b"EDGE 0 0 0 00001 0", b"EDGE 0 0 0 00000 0"):
        with pytest.raises(ValueError):
            phases(line)


def test_formal_control_needs_replayable_countermodel():
    from scripts.prove_guard_chain import validate
    header = ("Final init constraint equation: \\valid = 1'0\n" * 2
              + "SAT proof finished - no model found: SUCCESS!\nSAT proof finished - model found: FAIL!\n")
    states = [dict(result=0, enable=1, allow=1, override_i=1, source=1, alt=1),
              dict(result=1, enable=0, allow=0, override_i=0, source=0, alt=0, mismatch=0, mutant_mismatch=1),
              dict(result=1, mismatch=0, mutant_mismatch=0)]
    log = header + "".join(f"{n} \\{pin} {bit} {bit} {bit}\n" for n, state in enumerate(states, 1)
                           for pin, bit in state.items())
    assert validate(log)["divergent_mutant_edges"] == [1]
    with pytest.raises(ValueError):
        validate(log.replace("SUCCESS!", "FAIL!"))
    with pytest.raises(ValueError):
        validate(log.replace("mutant_mismatch 1 1 1", "mutant_mismatch 0 0 0"))
