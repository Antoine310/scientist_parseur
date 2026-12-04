import pytest

from scripts.oracle_controller_formal_pr202 import verify_wiring
from scripts.run_controller_formal_pr202 import generate, input_widths


def source(ports):
    return "module cv32e40p_controller import cv32e40p_pkg::*;\n#(parameter P=0)\n(\n" + ports + "\n);"


def test_input_inventory_preserves_packed_width_and_nominal_enum_width():
    text = source("input logic clk,\ninput logic [1:0][31:0] wide,\n"
                  "input PrivLvl_t current_priv_lvl_i,\noutput logic result")
    assert input_widths(text) == {"clk": 1, "wide": 64, "current_priv_lvl_i": 2}


@pytest.mark.parametrize("ports", [
    "input logic [0:3] reversed",
    "input logic a, input logic a",
    "input integer int_port",
    "inout logic shared",
])
def test_input_inventory_refuses_unsupported_or_repeated_ports(ports):
    with pytest.raises(ValueError):
        input_widths(source(ports))


def test_generated_formal_clocks_are_independent_and_wiring_rejects_tied_port():
    ports = {"clk": 1, "clk_ungated_i": 1, "rst_n": 1, "current_priv_lvl_i": 2, "packed": 237,
             **{f"input_{i}": 1 for i in range(59)}}
    probe, harness = generate(ports, 1, 0)
    verify_wiring(ports, 1, 0, probe, harness)
    assert "(* anyseq *) wire clk;" in harness and "(* anyseq *) wire clk_ungated_i;" in harness
    with pytest.raises(AssertionError):
        verify_wiring(ports, 1, 0, probe.replace(".clk_ungated_i(clk_ungated_i)", ".clk_ungated_i(clk)"), harness)
