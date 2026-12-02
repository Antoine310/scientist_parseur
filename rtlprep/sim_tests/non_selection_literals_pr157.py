"""Fixture oracle independent of the AST literal decoder."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def local_literals(dut):
    dut.clk.value = 0
    dut.enable.value = 1
    await Timer(1, unit="ns")
    assert int(dut.scalar.value) == 1
    assert int(dut.wide.value) == (1 << 63) + 1
    assert int(dut.word.value) == 133
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled.value) == 2
    dut.clk.value = 0
    dut.enable.value = 0
    await Timer(1, unit="ns")
    assert int(dut.word.value) == 34
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.sampled.value) == 2
