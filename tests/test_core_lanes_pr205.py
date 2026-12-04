import pytest

from scripts.oracle_core_boot_pr203 import enabled_word
from scripts.oracle_core_lanes_pr205 import PROGRAMS, interpret, program


@pytest.mark.parametrize(("name", "byte_addr", "byte_enable", "half_addr", "half_enable", "word"), [
    ("byte1_half2", 0x41, 2, 0x42, 12, 0xFFFE8023),
    ("byte3_half0", 0x43, 8, 0x40, 3, 0x8000FFFE),
])
def test_subword_masks_and_signed_and_unsigned_signatures(name, byte_addr, byte_enable, half_addr, half_enable, word):
    results = interpret(PROGRAMS[name])
    assert results[1][1::2] == (byte_addr, byte_enable)
    assert results[6][1::2] == (half_addr, half_enable)
    assert [entry[2] for entry in results if entry[0] == "store" and entry[1] >= 0x44] == [
        128, 0xFFFFFF80, 65534, 0xFFFFFFFE, word,
    ]


def test_disabled_write_lanes_do_not_enter_the_comparison():
    assert enabled_word(0xFFFFFF80, 1) == 0x80
    assert enabled_word(0x80FFFFFF, 8) == 0x80000000
    assert enabled_word(0x01234567, 12) == 0x01230000


def test_unnaturally_aligned_halfword_is_outside_the_oracle():
    with pytest.raises(ValueError, match="unnatural alignment"):
        interpret(program(3, 1))
