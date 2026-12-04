from scripts.oracle_core_irq_pr208 import PROGRAMS, RESUME, SPIN
from scripts.oracle_core_trap_pr207 import interpret


def test_irq_firmware_images_differ_only_in_the_global_enable_value():
    enabled, masked = PROGRAMS.values()
    assert [i for i, words in enumerate(zip(enabled, masked, strict=True)) if words[0] != words[1]] == [6]


def test_machine_external_interrupt_sets_cause_and_resumes_at_adjusted_pc():
    result = interpret(PROGRAMS["irq_enabled"], irq_at=SPIN, terminal_pc=RESUME + 8)
    assert result["stores"] == [
        ("store", 0x4C, 1, 15),
        ("store", 0x40, 0x8000000B, 15),
        ("store", 0x48, SPIN, 15),
        ("store", 0x44, 22, 15),
    ]
    assert result["exceptions"] == [{"pc": SPIN, "cause": 0x8000000B, "handler": 0x200}]
    assert result["returns"] == [{"handler_pc": 0x218, "resume_pc": RESUME}]


def test_global_mask_prevents_modeled_handler_entry_with_same_pending_line():
    result = interpret(PROGRAMS["irq_globally_masked"], irq_at=SPIN, terminal_pc=SPIN)
    assert result["stores"] == [("store", 0x4C, 1, 15)]
    assert result["exceptions"] == result["returns"] == []
