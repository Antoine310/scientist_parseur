"""Four independent local oracles; no architectural CSR claim."""
import cocotb
from cocotb.triggers import Timer

def words():
    m=0xffffffff
    return [0,m,*[1<<i for i in range(32)],*[m^(1<<i) for i in range(32)]]

@cocotb.test()
async def status_projection(dut):
    dut.mhpmcounter_q.value=0;dut.csr_addr_i.value=0;dut.csr_access_ex.value=0;dut.alu_operand_b_ex.value=0;dut.priv_lvl_q.value=0
    for v in range(128):
        for fs in range(4):
            dut.mstatus_q.value=v;dut.mstatus_fs_q.value=fs
            await Timer(1,unit="ns")
            want=((v&1)<<17)|(((v>>1)&3)<<11)|(((v>>3)&1)<<7)|(((v>>4)&1)<<4)|(((v>>5)&1)<<3)|((v>>6)&1)
            assert int(dut.status_o.value)==want

@cocotb.test()
async def high_counter_projection(dut):
    dut.mstatus_q.value=0;dut.mstatus_fs_q.value=0;dut.priv_lvl_q.value=0;dut.csr_access_ex.value=0;dut.alu_operand_b_ex.value=0
    for i in range(32):
        for v in words():
            # Distinct unselected words and low halves distinguish offset and lane errors.
            bank=sum((((v if j==i else v^0xffffffff) <<32)|(0x10203040^j))<<(64*j) for j in range(32))
            dut.mhpmcounter_q.value=bank;dut.csr_addr_i.value=0xa00+i
            await Timer(1,unit="ns")
            assert int(dut.counter_o.value)==v

@cocotb.test()
async def privilege_projection(dut):
    dut.mstatus_q.value=0;dut.mstatus_fs_q.value=0;dut.mhpmcounter_q.value=0;dut.csr_addr_i.value=0;dut.csr_access_ex.value=0;dut.alu_operand_b_ex.value=0
    for v in range(4):
        dut.priv_lvl_q.value=v
        await Timer(1,unit="ns")
        assert int(dut.privilege_o.value)==0

@cocotb.test()
async def enum_cast_projection(dut):
    dut.mstatus_q.value=0;dut.mstatus_fs_q.value=0;dut.mhpmcounter_q.value=0;dut.csr_addr_i.value=0;dut.priv_lvl_q.value=0
    for s in range(2):
        for v in range(4096):
            for high in (0,0xabcde000):
                dut.csr_access_ex.value=s;dut.alu_operand_b_ex.value=high|v
                await Timer(1,unit="ns")
                assert int(dut.csr_addr_int.value)==s*v
