"""Exhaustive defined binary fixture inputs."""
from itertools import product

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def muxes(dut):
    dut.clk_i.value = 0
    for s, x, y, a, b in product(range(2), range(2), range(2), range(16), range(16)):
        dut.select_i.value = s
        dut.x_i.value = x
        dut.y_i.value = y
        dut.a_i.value = a
        dut.b_i.value = b
        await Timer(1, unit="ns")
        assert int(dut.scalar_o.value) == s*x + (1-s)*y
        assert int(dut.mux_o.value) == s*a + (1-s)*b
        assert int(dut.composed_o.value) == (1-s)*a + s*b
