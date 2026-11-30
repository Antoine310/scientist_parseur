"""Independent arithmetic/boolean oracle, exhaustive scalar domain, walking bits."""
from itertools import product
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def high_composition(dut):
    for load,op0,op1,zero,sa,sb,prev in product((0,1),repeat=7):
        for j in range(32):
            a=(sa<<31)|(1<<(j%31))
            b=1<<j;reg=(1<<((j+7)%32));result=(1<<32)-1-(1<<((j+11)%32))
            en=j%2;inv=(j//2)%2;cmp=(j//4)%2
            inputs={"LoadEn_S":load,"OpCode_SI":op0+2*op1,"OpBIsZero_SI":zero,
                "OpA_DI":a,"OpBSign_SI":sb,"ResInv_SP":prev,"OpB_DI":b,
                "BReg_DP":reg,"ResReg_DP":result,"ResRegEn_S":en,"CompInv_SP":inv,"ABComp_S":cmp}
            for name,v in inputs.items():getattr(dut,name).value=v
            await Timer(1,unit="ns")
            expected={"PmSel_S":int(bool(load and (not op0 or sa==sb))),
                      "BMux_D":b if load else inv*(1<<31)+reg//2,
                      "ResInv_SN":int(bool((not zero or op1) and op0 and sa!=sb)) if load else prev,
                      "ResReg_DN":0 if load else cmp*(1<<31)+result//2 if en else result}
            for name,v in expected.items():
                assert int(getattr(dut,name).value)==v,(name,inputs,v)
