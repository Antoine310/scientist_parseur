"""Fixture-only oracle: local copy is not necessarily the final value."""
from itertools import product
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def procedural_bit_copy(dut):
    for mode,en,override in product(range(8),(0,1),(0,1)):
        for word in [0,0xffffffff,*[1<<i for i in range(32)],*[0xffffffff^(1<<i) for i in range(32)]]:
            dut.mode_i.value=mode
            dut.enable_i.value=en
            dut.override_i.value=override
            dut.instr_rdata_i.value=word
            await Timer(1,unit="ns")
            bit=(word//16384)%2
            assert int(dut.scalar_replication_c_o.value)==int(en and mode in (0,1) and bit)
            assert int(dut.fpu_op_mod.value)==int(override or (en and mode in (2,3) and bit))
