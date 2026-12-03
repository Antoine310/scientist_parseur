"""Compare the fixture against independent binary integer expectations."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def comparisons(dut):
    dut.clk_i.value = 0
    for select, a, b in itertools.product(range(2), range(16), range(16)):
        dut.select_i.value = select
        dut.a.value = a
        dut.b.value = b
        await Timer(1, unit="ns")
        assert int(dut.equal_o.value) == int(a == b)
        assert int(dut.mismatch_o.value) == int(a != 6)
        assert int(dut.enum_o.value) == select
        assert int(dut.package_o.value) == int(a == 9)
        dut.clk_i.value = 1
        await Timer(1, unit="ns")
        assert int(dut.sampled_o.value) == int(a == b)
        dut.clk_i.value = 0
