"""Fixture oracle using independent arithmetic and distinct lane values."""

from itertools import product

import cocotb
from cocotb.triggers import Timer


SIGNED_WORDS = (0, 1, 0x7fff, 0x8000, 0xffff, 0x10000, 0x10001, 0x1ffff)


@cocotb.test()
async def omitted_selected_cast(dut):
    for field, lane, enable, noise in product(range(32), SIGNED_WORDS, range(2), range(2)):
        dut.word_i.value = field + noise * 0xffffffe0
        dut.bank_i.value = (lane << 17) + (0x1ffff - lane if noise else 0)
        dut.enable_i.value = enable
        await Timer(1, unit="ns")
        signed = lane - 0x20000 * int(lane >= 0x10000)
        assert int(dut.signed_o.value) == signed % (1 << 32)
        assert int(dut.unsigned_o.value) == field * enable
