"""Exhaust both documented Boolean guard domains in the fixture."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def guards(dut):
    dut.clk_i.value = 0
    for select, b, busy in itertools.product((0, 1), repeat=3):
        dut.select_i.value = select
        dut.b.value = b
        dut.busy.value = busy
        await Timer(1, unit="ns")
        assert int(dut.short_o.value) == (6 if select == b == 0 else 5)
        assert int(dut.long_o.value) == (13 if (select + b) * (1 - busy) > 0 else 1)
