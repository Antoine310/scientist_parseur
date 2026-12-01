"""Three separate binary local simulation oracles."""
from itertools import product
import cocotb
from cocotb.triggers import Timer

def words():
    m=0xffff
    return [0,m,*[1<<i for i in range(16)],*[m^(1<<i) for i in range(16)]]

@cocotb.test()
async def event_reduction(dut):
    dut.csr_addr_i.value=0;dut.csr_we_int.value=0;dut.exec_i.value=0
    # Deliberately drive every non-selected lane high, and upper halves high.
    other=((1<<1024)-1)^((0xffff)<<(32*3))
    for lo,hi,inh,event,mask in product((0,1),(0,1),(0,1),words(),words()):
        dut.mhpmcounter_write_lower.value=0xfffffff7|(lo<<3)
        dut.mhpmcounter_write_upper.value=0xfffffff7|(hi<<3)
        dut.mcountinhibit_q.value=0xfffffff7|(inh<<3)
        dut.hpm_events.value=event
        dut.mhpmevent_q.value=other|(mask<<(32*3))
        await Timer(1,unit="ns")
        expected=int(not (lo or hi or inh) and bool(event&mask))<<3
        assert int(dut.mhpmcounter_write_increment.value)==expected

@cocotb.test()
async def enum_decode(dut):
    dut.mhpmcounter_write_lower.value=0;dut.mhpmcounter_write_upper.value=0;dut.mcountinhibit_q.value=0
    dut.hpm_events.value=0;dut.mhpmevent_q.value=0;dut.exec_i.value=0
    for a,e in product(range(4096),(0,1)):
        dut.csr_addr_i.value=a;dut.csr_we_int.value=e
        await Timer(1,unit="ns")
        assert int(dut.mhpmevent_we.value)==int(e==1 and 0x323<=a<=0x33f)

@cocotb.test()
async def trigger_concat(dut):
    dut.mhpmcounter_write_lower.value=0;dut.mhpmcounter_write_upper.value=0;dut.mcountinhibit_q.value=0
    dut.hpm_events.value=0;dut.mhpmevent_q.value=0;dut.csr_addr_i.value=0;dut.csr_we_int.value=0
    for v in (0,1):
        dut.exec_i.value=v
        await Timer(1,unit="ns")
        assert int(dut.tmatch_control_rdata.value)==0x28001040+4*v
