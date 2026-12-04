import pytest

from scripts.oracle_core_branch_load_pr226 import PROGRAMS
from scripts.oracle_core_memory_pr204 import interpret


@pytest.mark.parametrize(("direction", "taken", "next_pc", "signature"), (
    ("taken", True, 0x11C, 26), ("fallthrough", False, 0x118, 14),
))
def test_branch_images_differ_only_in_the_branch_condition(direction, taken, next_pc, signature):
    words = PROGRAMS[f"branch_load_{direction}_next"]
    alternate = PROGRAMS[f"branch_load_{'fallthrough' if taken else 'taken'}_delayed"]
    assert [i for i, pair in enumerate(zip(words, alternate, strict=True)) if pair[0] != pair[1]] == [5]
    operations, branches = interpret(words)
    assert branches == [{"source_pc": 0x114, "taken": taken, "next_pc": next_pc}]
    assert operations == [("store", 0x40, 19, 15), ("load", 0x40, 19, 15), ("store", 0x44, signature, 15)]
