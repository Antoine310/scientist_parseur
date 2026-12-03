"""Independent output checks for binary fill in direct and guarded sites."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fills(dut):
    dut.clk.value = 0
    dut.enable.value = 1
    await Timer(1, unit="ns")
    assert int(dut.clear.value) == 0
    assert int(dut.wide.value) == (1 << 64) - 1
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled.value) == (1 << 12) - 1
    dut.clk.value = 0
    dut.enable.value = 0
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled.value) == 0
