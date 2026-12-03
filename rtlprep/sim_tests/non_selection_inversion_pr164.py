"""Exhaustive binary inputs of the independent inversion fixture."""
from itertools import product

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def inversions(dut):
    for select, word, other in product(range(2), range(16), range(16)):
        dut.select_i.value = select
        dut.word_i.value = word
        dut.other_i.value = other
        await Timer(1, unit="ns")
        assert int(dut.logical_o.value) == 1 - select
        assert int(dut.scalar_o.value) == 1 - select
        assert int(dut.vector_o.value) == 15 - word
        assert int(dut.composed_o.value) == 15 - (word | other)
