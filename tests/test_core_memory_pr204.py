import pytest

from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret


@pytest.mark.parametrize(("name", "taken", "destination", "signature"), [
    ("branch_taken", True, 0x11C, 17),
    ("branch_not_taken", False, 0x118, 115),
])
def test_branch_signature_discriminates_branch_after_read(name, taken, destination, signature):
    transactions, branches = interpret(PROGRAMS[name])
    assert transactions == [
        ("store", 0x40, 0xFFFFFFF9, 15),
        ("load", 0x40, 0xFFFFFFF9, 15),
        ("store", 0x44, signature, 15),
    ]
    assert branches == [{"source_pc": 0x114, "taken": taken, "next_pc": destination}]


def test_reference_model_reports_unaligned_access_and_out_of_budget_branch():
    program = list(PROGRAMS["branch_taken"])
    program[0] = 0x04100093  # addi x1,x0,65
    with pytest.raises(ValueError, match="aligned word-memory"):
        interpret(program)
    with pytest.raises(ValueError, match="reference budget"):
        interpret((0x00000063, 0x0000006F))  # beq x0,x0,0
