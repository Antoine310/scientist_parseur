from scripts.oracle_core_trap_pr207 import interpret
from scripts.oracle_core_wfi_trap_pr211 import PROGRAMS, RESUME


def test_wfi_irq_records_next_pc_and_returns_to_it_without_csr_adjustment():
    result = interpret(PROGRAMS["wfi_trap_enabled"], irq_at=RESUME, terminal_pc=RESUME + 8)
    assert result["stores"] == [
        ("store", 0x4C, 1, 15),
        ("store", 0x40, 0x8000000B, 15),
        ("store", 0x48, 0x12C, 15),
        ("store", 0x44, 22, 15),
    ]
    assert result["returns"] == [{"handler_pc": 0x210, "resume_pc": 0x12C}]


def test_global_mask_control_changes_one_word_and_keeps_wake_path():
    enabled, masked = PROGRAMS.values()
    assert [i for i, words in enumerate(zip(enabled, masked, strict=True)) if words[0] != words[1]] == [6]
    reference = interpret(masked, irq_at=RESUME, terminal_pc=RESUME + 8)
    assert reference["exceptions"] == reference["returns"] == []
    assert reference["controller_tail"][-6:] == [[5, 8], [8, 9], [9, 3], [3, 2], [2, 4], [4, 5]]
    assert reference["stores"] == [("store", 0x4C, 1, 15), ("store", 0x44, 22, 15)]
