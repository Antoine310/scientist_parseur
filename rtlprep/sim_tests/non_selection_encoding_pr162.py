"""Independent output oracle for the two enum encodings."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def encodings(dut):
    for select, expected in ((0, 2), (1, 5)):
        dut.select_i.value = select
        await Timer(1, unit="ns")
        assert int(dut.encoded_o.value) == expected
