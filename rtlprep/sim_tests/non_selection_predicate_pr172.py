"""Observe the Boolean fixture and its clocked output under all binary stimuli."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def predicates(dut):
    dut.clk_i.value = 0
    for select, enable, a, b in itertools.product(range(2), range(2), range(8), range(8)):
        for port, value in ((dut.select_i, select), (dut.enable, enable), (dut.a, a), (dut.b, b)):
            port.value = value
        await Timer(1, unit="ns")
        assert int(dut.logic_o.value) == int((a == b and enable) or a == 5)
        assert int(dut.enum_o.value) == select
        dut.clk_i.value = 1
        await Timer(1, unit="ns")
        assert int(dut.sampled_o.value) == int(a != b and enable)
        dut.clk_i.value = 0
