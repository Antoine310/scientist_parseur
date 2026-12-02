"""Exhaustive control inputs, with off-field bits toggled independently."""
from itertools import product

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def omitted_enum_mux(dut):
    word_noise = 0xffffffff ^ (1 << 25) ^ (31 << 15)
    for addr_bit, word_bit, csr_field, override, noise in product(
        range(2), range(2), range(32), range(2), range(2)
    ):
        dut.addr_i.value = 2 * addr_bit + noise * 0xfffffffd
        dut.word_i.value = (word_bit << 25) | (csr_field << 15) | (noise * word_noise)
        dut.override_i.value = override
        await Timer(1, unit="ns")
        observed = tuple(int(getattr(dut, name).value) for name in
                         ("state_o", "pack_a_o", "pack_b_o", "set_o", "clear_o"))
        expected = (4 if override else 3 * addr_bit, 56 + word_bit, 56 + word_bit,
                    2 * bool(csr_field), 3 * bool(csr_field))
        assert observed == expected, (addr_bit, word_bit, csr_field, override, noise, observed)
