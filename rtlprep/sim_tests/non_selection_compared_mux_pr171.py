"""Independent integer oracle with both guard outcomes, including enum guards."""
import itertools

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def compared_muxes(dut):
    dut.clk_i.value = 0
    for select, a, b, x in itertools.product(range(2), range(4), range(4), range(16)):
        y = 15 - x
        for port, value in ((dut.select_i, select), (dut.a, a), (dut.b, b), (dut.x, x), (dut.y, y)):
            port.value = value
        await Timer(1, unit="ns")
        assert int(dut.signal_o.value) == (x if a == b else y)
        assert int(dut.literal_o.value) == (3 if a != 2 else x)
        assert int(dut.package_o.value) == (9 if select else 5)
