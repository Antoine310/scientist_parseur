import pytest

from scripts.oracle_controller_formal_pr199 import TOP, cover_transition, witness_values
from scripts.run_reset_formal_pr48 import config


def vcd(frames):
    variables = {"smt_step": "t", "rst_n": "n1", "clk": "n2", "d": "n3", "q": "n4"}
    lines = ["$var integer 32 t smt_step $end", f"$scope module {TOP} $end"]
    lines.extend(f"$var wire {5 if key in ('d', 'q') else 1} {code} {key} $end"
                 for key, code in variables.items() if key != "smt_step")
    lines.extend(("$upscope $end", "$enddefinitions $end"))
    for i, frame in enumerate(frames):
        lines.extend((f"#{i * 10}", f"b{i:b} t"))
        lines.extend(f"b{value:b} {variables[key]}" for key, value in zip(("rst_n", "clk", "d", "q"), frame, strict=True))
        lines.extend((f"#{i * 10 + 5}", "0!"))
    return "\n".join(lines)


def test_cover_requires_observed_event_and_ignores_clock_only_vcd_timestamps():
    sample = vcd([(1, 0, 13, 5), (1, 1, 5, 13)])
    assert cover_transition(sample) == "sample_decode_to_debug_flush"
    assert len(witness_values(sample, (TOP,), ("rst_n", "clk", "d", "q"))) == 2
    with pytest.raises(ValueError):
        cover_transition(vcd([(1, 1, 13, 5), (1, 1, 5, 13)]))


def test_cover_distinguishes_asynchronous_reset_and_hold():
    prior = (1, 0, 13, 5)
    assert cover_transition(vcd([prior, (0, 0, 1, 0)])) == "asynchronous_reset_from_decode"
    assert cover_transition(vcd([prior, (1, 0, 13, 5)])) == "hold_decode_with_distinct_d"


def test_formal_configuration_keeps_native_and_historical_slang_frontends():
    files = ["model.sv", "properties.sv"]
    native = config("prove", files, "properties")
    ras = config("prove", files, "properties", ras=True, plugin=True)
    extended = config("prove", files, "properties", slang_top="controller")
    assert "read -formal -sv model.sv properties.sv" in native
    assert "plugin -i slang\nread_slang --top ras_formal_probe model.sv" in ras
    assert "read_slang --top controller model.sv\nread -formal -sv properties.sv" in extended
