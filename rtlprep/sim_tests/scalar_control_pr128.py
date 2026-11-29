"""Independent binary RTL oracle; all scalar inputs, word mismatch witnesses."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def scalar_controls(dut):
    for v in range(64):
        a,b,c,d,x,y = [(v >> i) & 1 for i in range(6)]
        dut.a.value, dut.b.value, dut.c.value, dut.d.value = a,b,c,d
        dut.bits_i.value = x | (y << 1)
        expected_events = a | ((a and not b) << 1) | (c << 2) | ((b and not c) << 3) | (d << 4)
        # Four base patterns, each with equality and every single-bit mismatch.
        for pc in (0, 0xffffffff, 0xaaaaaaaa, 0x55555555):
            for diff in (0, *(1 << i for i in range(32))):
                dut.pc.value, dut.value_i.value = pc, pc ^ diff
                await Timer(1, unit="ns")
                assert int(dut.off_events.value) == 0
                assert int(dut.on_events.value) == expected_events
                assert int(dut.off_fregs.value) == 0
                assert int(dut.on_fregs.value) == int((a and x) or (b and y))
                assert int(dut.trigger_match.value) == int(bool(a) and diff == 0)
                assert int(dut.stall.value) == int(bool(b) and ((c and y) or d))
