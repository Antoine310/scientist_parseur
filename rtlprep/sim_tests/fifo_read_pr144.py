"""Defined-binary local read: independently vary inactive word and bypass."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def depth_two_read(dut):
    m=0xffffffff
    words=[0,m,*[1<<i for i in range(32)],*[m^(1<<i) for i in range(32)]]
    for s in (0,1):
        for v in words:
            for other,bypass in ((0,0),(m,m),(v^m,v),(0x12345678,0xdeadbeef)):
                bank=(v<<(32*s))|(other<<(32*(1-s)))
                dut.read_pointer_q.value=s;dut.mem_q.value=bank;dut.data_i.value=bypass
                await Timer(1,unit="ns")
                assert int(dut.data_o.value)==((bank>>(32*s))&m)
