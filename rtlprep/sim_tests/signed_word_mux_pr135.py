"""Exhaustive binary opcode and gate domain; walking ones/zeros and extremes."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def signed_word_mux(dut):
    for op in range(128):
        for en in (0,1):
            for word in [0,0xffffffff,*[1<<i for i in range(32)],*[0xffffffff^(1<<i) for i in range(32)]]:
                dut.operator_i.value=op
                dut.shift_op_a.value=word
                dut.shift_arithmetic.value=en
                await Timer(1,unit="ns")
                upper=word if op==38 else (0xffffffff if en and word>=2**31 else 0)
                expected=upper*2**32+word
                assert int(dut.shift_op_a_32.value)==expected,(op,en,word,expected)
