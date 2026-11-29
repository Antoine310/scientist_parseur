"""Independent binary oracle, independent clock edges and input values."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def generated_instances(dut):
    dut.clk_a.value = dut.clk_b.value = 0
    dut.a.value = dut.b.value = 0
    await Timer(1, unit="ns")
    dut.clk_a.value = dut.clk_b.value = 1
    await Timer(1, unit="ns")
    qa = qb = 0
    for v in range(64):
        dut.clk_a.value = dut.clk_b.value = 0
        a,b,ca,cb = [(v >> i)&1 for i in range(4)]
        dut.a.value = a
        dut.b.value = b
        await Timer(1, unit="ns")
        dut.clk_a.value = ca
        dut.clk_b.value = cb
        if ca:
            qa = a
        if cb:
            qb = b
        await Timer(1, unit="ns")
        assert int(dut.qa.value) == qa
        assert int(dut.qb.value) == qb
