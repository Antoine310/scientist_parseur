"""Independent binary event oracle: separate clocks, guards and homonyms."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def scoped_event_oracle(dut):
    dut.clk.value = 0
    dut.other_clk.value = 0
    dut.inner_en.value = 1
    dut.outer_en.value = 1
    dut.inner_src.value = 0
    dut.outer_src.value = 0
    dut.data_i.value = 0
    await Timer(1, unit="ns")
    dut.clk.value = 1
    dut.other_clk.value = 1
    await Timer(1, unit="ns")
    inner = outer = bit = pair = 0
    for v in range(128):
        dut.clk.value = 0
        dut.other_clk.value = 0
        i, o, ie, oe, d, ci, co = [(v >> n) & 1 for n in range(7)]
        dut.inner_src.value = i
        dut.outer_src.value = o
        dut.inner_en.value = ie
        dut.outer_en.value = oe
        dut.data_i.value = d
        await Timer(1, unit="ns")
        dut.clk.value = ci
        dut.other_clk.value = co
        if ci:
            if ie:
                inner = i
            bit = d
            pair = (i << 1) | o
        if co and oe:
            outer = o
        await Timer(1, unit="ns")
        assert int(dut.q_inner.value) == inner
        assert int(dut.q_scoped.value) == inner
        assert int(dut.q_outer.value) == outer
        assert int(dut.bit_q.value) & 1 == bit
        assert (int(dut.range_q.value) >> 1) & 3 == pair
