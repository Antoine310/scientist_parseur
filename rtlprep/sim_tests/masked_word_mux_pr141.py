"""Independent conditional oracle, all binary controls, walking ones/zeros."""
from itertools import product
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def masked_word_mux(dut):
    mask=0xffffffff
    words=[0,mask,*[1<<i for i in range(32)],*[mask^(1<<i) for i in range(32)]]
    for s,i,a,b in product(range(2),range(2),words,words):
        dut.is_clpx_i.value=s
        dut.clpx_img_i.value=i
        dut.dot_short_op_b_ext.value=a
        dut.dot_op_c_i.value=b
        await Timer(1,unit="ns")
        expected=b if not s else 0 if i else a
        assert int(dut.accumulator.value)==expected
