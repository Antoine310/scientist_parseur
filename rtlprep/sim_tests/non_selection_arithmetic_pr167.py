"""Exhaustive binary inputs of the arithmetic fixture."""
from itertools import product

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def arithmetic(dut):
    dut.clk_i.value = 0
    for s, a, b in product(range(2), range(16), range(16)):
        dut.select_i.value = s
        dut.a_i.value = a
        dut.b_i.value = b
        await Timer(1, unit="ns")
        assert int(dut.sum_o.value) == (a+b) % 16
        assert int(dut.inc_o.value) == (a+1) % 16
        assert int(dut.dec_o.value) == (a-1) % 16
        assert int(dut.rev_o.value) == (15-a) % 16
