"""Independent integer oracle for direct resizing on the RTL fixture."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def resizes(dut):
    for value in range(64):
        signed = (value % 32) - (32 if value % 32 >= 16 else 0)
        dut.unsigned_i.value = value
        dut.signed_i.value = signed
        await Timer(1, unit="ns")
        assert int(dut.zero_o.value) == value
        assert int(dut.sign_o.value) == signed % 512
        assert int(dut.low_o.value) == value % 8
        assert int(dut.literal_o.value) == 5
