"""Independent fixture scoreboard: active edges, asynchronous reset, stability."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def generated_bit_nba(dut):
    mask=0xffffffff
    active=13
    async def tick():
        await Timer(1,unit="ns")
    def check(v):
        assert int(dut.q.value)==v
    dut.clk.value=0;dut.rst_n.value=1;dut.d.value=0
    await tick()
    dut.rst_n.value=0;await tick();check(mask)
    dut.clk.value=1;await tick();check(mask)
    dut.clk.value=0;await tick()
    dut.rst_n.value=1;await tick();check(mask)
    prev=mask
    for word in [0,mask,*[1<<i for i in range(32)],*[mask^(1<<i) for i in range(32)]]:
        dut.d.value=word;await tick();check(prev)
        dut.clk.value=1;await tick()
        prev=(mask-active)+(word&active);check(prev)
        dut.d.value=mask^word;await tick();check(prev)
        dut.clk.value=0;await tick();check(prev)
    dut.rst_n.value=0;await tick();check(mask)
