from scripts.oracle_core_illegal_pr240 import ILLEGAL, PROGRAMS, RESUME_PC, SIDE_PC, TRAP_PC, reference


def test_illegal_image_skips_the_side_store_and_saves_the_faulting_pc():
    trap, clean = PROGRAMS["illegal_trap_32"], PROGRAMS["illegal_nop_1"]
    changed, = [idx for idx, (before, after) in enumerate(zip(clean, trap, strict=True)) if before != after]
    assert 0x100 + 4 * changed == TRAP_PC and trap[changed] == ILLEGAL
    assert RESUME_PC == TRAP_PC + 8
    assert all(row[0] != SIDE_PC for row in reference(True))
    assert (SIDE_PC, "store", 0x48, 19, 15) in reference(False)
    assert (0x20C, "store", 0x54, TRAP_PC, 15) in reference(True)
