"""Exhaustive binary values of the combinational gate fixture."""
from itertools import product

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def gates(dut):
    dut.clk_i.value = 0
    for select, flag, a, b in product(range(2), range(2), range(16), range(16)):
        dut.select_i.value = select
        dut.flag_i.value = flag
        dut.a_i.value = a
        dut.b_i.value = b
        await Timer(1, unit="ns")
        assert int(dut.and_o.value) == select * flag
        assert int(dut.or_o.value) == max(select, flag)
        assert int(dut.band_o.value) == a & b
        assert int(dut.bor_o.value) == a | b
        assert int(dut.bxor_o.value) == a ^ b
        assert int(dut.composed_o.value) == a & (15 - b)
