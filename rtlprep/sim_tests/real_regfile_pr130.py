"""Independent architectural register scoreboard for the pinned original RTL."""
import cocotb
from cocotb.triggers import Timer

MASK=0xffffffff


async def reset(dut):
    dut.clk.value=0; dut.rst_n.value=1; dut.scan_cg_en_i.value=0
    dut.we_a_i.value=0; dut.we_b_i.value=0
    for port in ("a","b","c"):
        getattr(dut,f"raddr_{port}_i").value=0
    for port in ("a","b"):
        getattr(dut,f"waddr_{port}_i").value=0
        getattr(dut,f"wdata_{port}_i").value=0
    await Timer(1,unit="ns")
    dut.rst_n.value=0
    await Timer(1,unit="ns")
    dut.rst_n.value=1
    await Timer(1,unit="ns")


def drive(dut,aa,ab,da,db,ea,eb):
    dut.waddr_a_i.value=aa;dut.waddr_b_i.value=ab
    dut.wdata_a_i.value=da;dut.wdata_b_i.value=db
    dut.we_a_i.value=ea;dut.we_b_i.value=eb


async def scan(dut,model):
    # Read every integer register and a disabled FP-bank location on all ports.
    for i in range(32):
        indices=(i,(i+7)%32,(i+13)%32)
        for port,idx in zip(("a","b","c"),indices):
            getattr(dut,f"raddr_{port}_i").value=idx
        await Timer(1,unit="ns")
        for port,idx in zip(("a","b","c"),indices):
            assert int(getattr(dut,f"rdata_{port}_o").value)==model[idx],(port,idx,model[idx])
    for port in ("a","b","c"):
        getattr(dut,f"raddr_{port}_i").value=32
    await Timer(1,unit="ns")
    for port in ("a","b","c"):
        assert int(getattr(dut,f"rdata_{port}_o").value)==0


@cocotb.test()
async def collision_priority(dut):
    await reset(dut)
    dut.raddr_a_i.value=7
    drive(dut,7,7,0x11223344,0x55667788,1,1)
    await Timer(1,unit="ns")
    assert int(dut.rdata_a_o.value)==0
    dut.clk.value=1
    await Timer(1,unit="ns")
    got=int(dut.rdata_a_o.value)
    assert got==0x55667788,f"PR130_PRIORITY_MISMATCH expected=55667788 actual={got:08x}"


@cocotb.test()
async def disjoint_and_hold(dut):
    await reset(dut)
    model=[0]*32
    await scan(dut,model)
    for j in range(128):
        aa=(j*7)%64
        ab=(aa+17)%64
        ea,eb=j&1,(j>>1)&1
        da=(0x87654321 ^ (j*0x1234567))&MASK
        db=(0x23456789 ^ (j*0x7654321))&MASK
        drive(dut,aa,ab,da,db,ea,eb)
        await Timer(1,unit="ns")
        await scan(dut,model)
        dut.clk.value=1
        await Timer(1,unit="ns")
        if ea and 0<aa<32: model[aa]=da
        if eb and 0<ab<32: model[ab]=db
        await scan(dut,model)
        dut.clk.value=0
        await Timer(1,unit="ns")
        if j in (63,127):
            dut.rst_n.value=0
            await Timer(1,unit="ns")
            model=[0]*32
            await scan(dut,model)
            dut.rst_n.value=1
            await Timer(1,unit="ns")
