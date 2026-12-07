import pytest

from scripts.oracle_core_trap_pr207 import ECALL, FLUSH, PROGRAMS, RETURN, interpret


def test_ecall_handler_captures_cause_and_faulting_pc_before_resuming():
    result = interpret(PROGRAMS["ecall"])
    assert result["stores"] == [
        ("store", 0x40, 11, 15),
        ("store", 0x48, 0x110, 15),
        ("store", 0x44, 22, 15),
    ]
    assert result["exceptions"] == [{"pc": 0x110, "cause": 11, "handler": 0x200}]
    assert result["returns"] == [{"handler_pc": 0x218, "resume_pc": 0x114}]
    assert result["controller_tail"] == FLUSH * 5 + RETURN


def test_nop_control_preserves_resume_signature_without_entering_handler():
    ecall, control = PROGRAMS.values()
    assert [i for i, words in enumerate(zip(ecall, control, strict=True)) if words[0] != words[1]] == [4]
    result = interpret(control)
    assert result["stores"] == [("store", 0x44, 22, 15)]
    assert result["exceptions"] == result["returns"] == []
    assert max(result["modeled_pcs"]) < 0x200


def test_oracle_refuses_nested_traps_and_nonprofile_mtvec():
    production = list(PROGRAMS["ecall"])
    production[64] = ECALL
    with pytest.raises(ValueError, match="instruction outside trap oracle"):
        interpret(production)
    production[0] = 0x10000093  # addi x1,x0,0x100
    with pytest.raises(ValueError, match="CSR write outside restricted trap profile"):
        interpret(production)
