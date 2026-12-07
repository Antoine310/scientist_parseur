import pytest

from scripts.oracle_external_isa_pr214 import reconcile


TRACE = """REF_STORE 00000041 1 00000080
REF_STEP 00000100 002080a3 00000104 00000000
REF_LOAD 00000041 1 00000080
REF_STEP 00000104 0010c183 00000108 00000000
REF_STEP 00000108 0000006f 00000108 00000000
"""
WORDS = [0x002080A3, 0x0010C183, 0x6F]
BUS = {"store_signature": [[0x41, 0x8000, 2]],
       "data_transactions": [["store", 0x41, 0x80F0, 2], ["load", 0x41, 0xABC08023, 2]]}


def test_external_byte_values_compare_against_the_active_rtl_bus_lanes():
    result = reconcile(TRACE, WORDS, [BUS], [])
    assert result["external_memory"] == [["store", 0x41, 1, 128], ["load", 0x41, 1, 128]]


def test_external_oracle_refuses_different_rtl_words_and_nonsequential_reference_steps():
    with pytest.raises(AssertionError):
        reconcile(TRACE.replace("00000104 0010c183", "00000104 0010c184"), WORDS, [BUS], [])
    with pytest.raises(AssertionError):
        reconcile(TRACE.replace("002080a3 00000104", "002080a3 00000108"), WORDS, [BUS], [])
