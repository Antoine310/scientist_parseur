"""Stimulus with signed boundaries, distinct packed lanes and extra high bits."""

import random

import cocotb
from cocotb.triggers import Timer


def signed(value, width):
    return value - (1 << width) * (value >= 1 << (width - 1))


@cocotb.test()
async def omitted_selected_sum(dut):
    rng = random.Random(150)
    for case in range(512):
        chars = [rng.getrandbits(18) for _ in range(4)]
        shorts = [rng.getrandbits(34) for _ in range(2)]
        c = rng.getrandbits(32)
        if case < 16:
            chars = [((1 << 17) - 1 + (case >> i & 1)) for i in range(4)]
            shorts = [0x7fffffff + (case >> i & 1) + ((case % 4) << 32) for i in range(2)]
            c = 0x7fffffff + (case >> 2 & 1)
        dut.chars_i.value = sum(value << (i * 18) for i, value in enumerate(chars))
        dut.shorts_i.value = sum(value << (i * 34) for i, value in enumerate(shorts))
        dut.c_i.value = c
        await Timer(1, unit="ns")
        expected_char = sum(signed(value, 18) for value in chars) + signed(c, 32)
        expected_short = sum(signed(value & 0xffffffff, 32) for value in shorts) + signed(c, 32)
        assert int(dut.char_o.value) == expected_char % (1 << 32)
        assert int(dut.short_o.value) == expected_short % (1 << 33)
