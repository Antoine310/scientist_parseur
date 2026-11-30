"""Independent event-driven fixture scoreboard, including no-edge stability."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def local_priority(dut):
    dut.clk.value=0
    dut.rst_n.value=1
    dut.en_a.value=0; dut.en_b.value=0
    dut.a.value=0; dut.b.value=0
    await Timer(1,unit="ns")
    dut.rst_n.value=0
    await Timer(1,unit="ns")
    assert int(dut.mem.value)==0
    dut.rst_n.value=1
    previous=0
    for j in range(64):
        ea,eb=j&1,(j>>1)&1
        a=(0x12345678 ^ (j*0x10203)) & 0xffffffff
        b=(0xfedcba98 ^ (j*0x30401)) & 0xffffffff
        dut.en_a.value=ea<<1; dut.en_b.value=eb<<1
        dut.a.value=a; dut.b.value=b
        await Timer(1,unit="ns")
        assert int(dut.mem.value)==previous<<32
        dut.clk.value=1
        await Timer(1,unit="ns")
        if ea: previous=a
        if eb: previous=b
        assert int(dut.mem.value)==previous<<32
        dut.clk.value=0
        await Timer(1,unit="ns")
    dut.rst_n.value=0
    await Timer(1,unit="ns")
    assert int(dut.mem.value)==0
