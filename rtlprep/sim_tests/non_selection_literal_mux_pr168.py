"""Check both selectors over all runtime words against hand-coded expectations."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def literal_muxes(dut):
    dut.clk_i.value = 0
    for select in range(2):
        for word in range(16):
            dut.select_i.value = select
            dut.word_i.value = word
            await Timer(1, unit="ns")
            assert int(dut.true_literal_o.value) == (9 if select else word)
            assert int(dut.false_literal_o.value) == (word if select else 6)
            assert int(dut.both_literal_o.value) == (3 if select else 12)
