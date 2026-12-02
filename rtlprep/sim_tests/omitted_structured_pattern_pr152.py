"""Fixture oracle exercises every selected input combination and the guard."""

from itertools import product

import cocotb
from cocotb.triggers import Timer

PACKED_TO_INPUT = (17, 11, 12, 7, 4, 3, 0)


@cocotb.test()
async def omitted_structured_pattern(dut):
    noise = 0xffffffff ^ sum(1 << i for i in PACKED_TO_INPUT)
    for wanted, enable, unrelated in product(range(128), range(2), range(2)):
        word = sum(((wanted >> dst) & 1) << src for dst, src in enumerate(PACKED_TO_INPUT))
        dut.data_i.value = word | (noise * unrelated)
        dut.enable_i.value = enable
        await Timer(1, unit="ns")
        assert int(dut.value_o.value) == wanted * enable
