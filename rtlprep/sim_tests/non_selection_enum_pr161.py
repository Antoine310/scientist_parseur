"""Source-level encoding checks for explicit and implicit enum members."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def encodings(dut):
    dut.clk.value = 0
    dut.enable.value = 1
    await Timer(1, unit="ns")
    assert int(dut.command_o.value) == 5
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled_o.value) == 2
    dut.clk.value = 0
    dut.enable.value = 0
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled_o.value) == 2
