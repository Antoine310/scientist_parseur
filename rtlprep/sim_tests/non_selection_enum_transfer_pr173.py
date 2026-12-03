"""Check the packed and scalar enum transfers with direct numeric expectations."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def transfers(dut):
    dut.clk_i.value = 0
    dut.pair_i.value = 0
    for select in range(2):
        dut.select_i.value = select
        await Timer(1, unit="ns")
        expected = 1 + 4 * select
        assert int(dut.copy_o.value) == expected
        assert int(dut.stable_o.value) == 5
        assert int(dut.scalar_o.value) == 1
        dut.clk_i.value = 1
        await Timer(1, unit="ns")
        assert int(dut.sampled_o.value) == expected
        dut.clk_i.value = 0
