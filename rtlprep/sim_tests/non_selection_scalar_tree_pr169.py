"""Independent output and NBA observations on the dedicated fixture."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def scalar_trees(dut):
    dut.clk_i.value = 0
    for select, a, b, c in itertools.product((0, 1), repeat=4):
        for port, value in ((dut.select_i, select), (dut.a, a), (dut.b, b), (dut.c, c)):
            port.value = value
        await Timer(1, unit="ns")
        assert int(dut.comb_o.value) == int((a == 1 and b == 0) or (select == c == 1))
        assert int(dut.repeat_o.value) == int(b != c)
        dut.clk_i.value = 1
        await Timer(1, unit="ns")
        assert int(dut.sampled_o.value) == int((a == b == 0) != bool(c))
        dut.clk_i.value = 0
