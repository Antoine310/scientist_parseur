import pytest

from scripts.oracle_core_boot_pr203 import PROGRAMS
from scripts.oracle_ibex_boot_signature import check_mutated_store, verify

WORDS = PROGRAMS["change_addend"]
TRACE = """IBEX_IF_ACCEPT 1 80
IBEX_IF_RESPONSE 2 80 00800093
IBEX_IF_ACCEPT 3 84
IBEX_IF_RESPONSE 4 84 ffd00113
IBEX_IF_ACCEPT 5 88
IBEX_IF_RESPONSE 6 88 002081b3
IBEX_IF_ACCEPT 7 8c
IBEX_IF_RESPONSE 8 8c 04302023
IBEX_IF_ACCEPT 9 90
IBEX_STORE 9 40 00000005 f
IBEX_IF_RESPONSE 10 90 0000006f
IBEX_DATA_RESPONSE 10
IBEX_DONE 22
"""


def test_signature_and_mutation():
    assert verify(TRACE, WORDS)["store_signature"] == [[64, 5, 15]]
    assert check_mutated_store(TRACE, WORDS) == "sampled_write_byte_perturbation_refused"


@pytest.mark.parametrize(("old", "new", "reason"), [
    ("IBEX_IF_RESPONSE 6 88", "IBEX_IF_RESPONSE 6 84", "instruction response association"),
    ("IBEX_DATA_RESPONSE 10", "IBEX_DATA_RESPONSE 11", "store response time"),
])
def test_bad_ibex_bus_receipt(old, new, reason):
    with pytest.raises(ValueError, match=reason):
        verify(TRACE.replace(old, new), WORDS)
