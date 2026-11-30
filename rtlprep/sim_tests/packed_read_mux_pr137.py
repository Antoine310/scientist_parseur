"""All addresses on all ports, walking bit planes and independent bank tags."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def read_mux(dut):
    # Every port visits all 64 addresses for every pattern; odd strides
    # permute the addresses without making the three read ports identical.
    for pattern in range(66):
        words=[((0x9e3779b9*(a+1))&0xffffffff) if pattern==64 else
               (0xffffffff^(0x9e3779b9*(a+1)&0xffffffff)) if pattern==65 else
               (1<<((pattern+a)%32)) if pattern<32 else
               (0xffffffff^(1<<((pattern+a)%32))) for a in range(64)]
        dut.mem.value=sum(v<<(32*i) for i,v in enumerate(words[:32]))
        dut.mem_fp.value=sum(v<<(32*i) for i,v in enumerate(words[32:]))
        for a in range(64):
            addresses=(a,(3*a+17)%64,(5*a+33)%64)
            for port,addr in zip("abc",addresses):
                getattr(dut,f"raddr_{port}_i").value=addr
            await Timer(1,unit="ns")
            for port,addr in zip("abc",addresses):
                assert int(getattr(dut,f"rdata_{port}_o").value)==words[addr],(pattern,port,addr)
