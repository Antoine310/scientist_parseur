"""Exhaustive binary local-copy fixture oracle."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def local_copies(dut):
    dut.clk.value = 0
    dut.enable.value = 1
    for seed in range(256):
        # A permutation tests every bit pattern. Adjacent steps differ.
        word = (29 * seed + 17) & 255
        unpacked = word if word < 128 else word - 256
        dut.data.value = unpacked
        await Timer(1, unit="ns")
        assert (int(dut.direct.value) & 255) == word
        dut.clk.value = 1
        await Timer(1, unit="ns")
        assert (int(dut.sampled.value) & 255) == word
        dut.clk.value = 0
    await Timer(1, unit="ns")
    dut.enable.value = 0
    dut.data.value = 0
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert (int(dut.sampled.value) & 255) == ((29 * 255 + 17) & 255)
