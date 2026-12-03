"""Fixture checks for all guards, sign inputs and shift amounts."""

from itertools import product

import cocotb
from cocotb.triggers import Timer

WORDS = (0, 0x7fffffff, 0x80000000, 0xffffffff)


@cocotb.test()
async def omitted_signed_concat(dut):
    for amount, hi, lo, enable, choose, carry, word in product(
        range(32), range(2), range(2), range(2), range(2), range(2), WORDS
    ):
        dut.choose_i.value = choose
        dut.carry_i.value = carry
        dut.sign_enable_i.value = enable
        dut.msb1_i.value = hi
        dut.msb0_i.value = lo
        dut.word_i.value = word
        dut.mac_i.value = word
        dut.amount_i.value = amount
        await Timer(1, unit="ns")
        expected_mux = word + (carry if choose else word // (1 << 31)) * (1 << 32)
        integer = word + enable * lo * (1 << 32) - enable * hi * (1 << 33)
        assert int(dut.mux_o.value) == expected_mux
        assert int(dut.shift_o.value) == (integer // (1 << amount)) % (1 << 34)
