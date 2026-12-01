"""Independent arithmetic/boolean oracle for the fixture only."""
from itertools import product
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def constant_prefix_mux(dut):
    for mode,write,priv,override in product(range(4),range(2),range(4),range(2)):
        dut.mode_i.value=mode
        dut.write_i.value=write
        dut.priv_i.value=priv
        dut.override_i.value=override
        await Timer(1,unit="ns")
        local=5+2*write if mode<3 else 8+3*int(priv!=0)
        expected=63 if override else local
        assert int(dut.cause_o.value)==expected
