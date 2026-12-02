"""Fixture oracle for distinct package and instance parameter declarations."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def local_package_values(dut):
    for level, expected in ((0, 3), (1, 10)):
        dut.enable.value = level
        await Timer(1, unit="ns")
        assert int(dut.word.value) == expected
        assert int(dut.wide.value) == 0xFEDCBA98
        assert int(dut.rejected.value) == 6
