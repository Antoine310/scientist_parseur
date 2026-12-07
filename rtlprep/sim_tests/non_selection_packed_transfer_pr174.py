"""Packed transfers, corner coordinate and a clocked assignment on a fixture."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def packed_transfers(dut):
    dut.clk_i.value = 0
    for value in range(64):
        dut.word_i.value = value
        await Timer(1, unit="ns")
        assert int(dut.copy_o.value) == value
        assert int(dut.filled_o.value) == 63
        assert int(dut.corner_o.value) == (value >> 5)
        dut.clk_i.value = 1
        await Timer(1, unit="ns")
        assert int(dut.sampled_o.value) == 0
        dut.clk_i.value = 0
