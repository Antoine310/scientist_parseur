import pytest

from scripts.oracle_core_illegal_pr240 import ILLEGAL
from scripts.oracle_external_isa_pr214 import parse_trace
from scripts.oracle_illegal_isa_pr241 import TRAPS
from scripts.oracle_memory_isa_pr230 import attributed_operations


def test_illegal_trap_whitelist_is_explicit_and_produces_no_memory_callback():
    words = (ILLEGAL, 0x6F)
    log = "REF_STEP 00000100 00002063 00000104 00000003\nREF_STEP 00000104 0000006f 00000104 00000000\n"
    with pytest.raises(AssertionError):
        parse_trace(log, words)
    assert attributed_operations(log, words, trapped_instructions=TRAPS) == []
    with pytest.raises(AssertionError):
        attributed_operations("REF_STORE 00000040 4 00000013\n" + log, words, trapped_instructions=TRAPS)
