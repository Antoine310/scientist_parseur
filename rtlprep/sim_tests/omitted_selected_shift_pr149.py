"""Fixture oracle exercises the sign boundary and ignores unrelated bits."""

from itertools import product

import cocotb
from cocotb.triggers import Timer

MASK = (1 << 17) - 1
WORDS = (0, MASK, 0x15555, 0x0aaaa, *(1 << i for i in range(17)),
         *(MASK ^ (1 << i) for i in range(17)))


@cocotb.test()
async def omitted_selected_shift(dut):
    for field, amount, noise in product(WORDS, range(4), range(2)):
        dut.data_i.value = (field << 15) | (noise * 0x100007fff)
        dut.shift_i.value = amount
        await Timer(1, unit="ns")
        signed = field - (1 << 17) * (field >= 1 << 16)
        assert int(dut.result_o.value) == (signed // (1 << amount)) % (1 << 16)
