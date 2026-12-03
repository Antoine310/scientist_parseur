"""Observe every selector pair on the enum mux fixture."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def enum_muxes(dut):
    dut.clk_i.value = 0
    for select, alternate in itertools.product((0, 1), repeat=2):
        dut.select_i.value = select
        dut.alternate_i.value = alternate
        await Timer(1, unit="ns")
        assert int(dut.constant_o.value) == 1 + 4 * select
        assert int(dut.mixed_o.value) == (1 if select else 5 + alternate)
