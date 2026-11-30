"""Exhaustive binary opcode domain, scalar levels and walking bit vectors."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def mux_words(dut):
    mask=(1<<32)-1
    for op in range(128):
        for sub in range(2):
            for j in range(32):
                a=1<<j;b=1<<((j+7)%32);neg=mask^a;c=mask^b
                m=1<<((j+13)%32);short=mask^m
                sign=j%2;mul=(op+j)%8
                for port,v in (("opcode_i",op),("mul_i",mul),("subrot_i",sub),
                               ("sign_i",sign),("a_i",a),("b_i",b),("neg_i",neg),
                               ("c_i",c),("mask_i",m),("short_i",short)):
                    getattr(dut,port).value=v
                await Timer(1,unit="ns")
                expected=(neg if op==20 else ((b%65536)*65536+a//65536) if sub else a,
                          m//2 if op in (28,29,30,31) else 0,
                          c if op==42 else sign*mask,
                          short//2 if mul==3 else 0)
                for port,v in zip(("adder_o","round_o","bins_o","short_o"),expected):
                    assert int(getattr(dut,port).value)==v,(port,op,sub,j,v)
