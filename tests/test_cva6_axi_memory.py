import pytest

from scripts.oracle_core_memory_pr204 import PROGRAMS
from scripts.oracle_cva6_axi_memory import verify

WORDS = PROGRAMS["branch_not_taken"]
TRACE = """BOOT_AR 258 80000000 0 01 3 1
BOOT_R 259 80000000 0 ff90011304000093 0
BOOT_R 260 80000008 0 0000a1830020a023 1
BOOT_AR 267 80000010 0 01 3 1
BOOT_R 268 80000010 0 00418463ffa00213 0
BOOT_R 269 80000018 0 0112829306200293 1
BOOT_AW 273 40 1 00 2
BOOT_W 273 fffffff9fffffff9 0f 1
BOOT_B 275 1
BOOT_AR 276 80000020 0 01 3 1
BOOT_R 277 80000020 0 0000006f0050a223 0
BOOT_R 278 80000028 0 0000001300000013 1
BOOT_AR 279 40 1 00 2 1
BOOT_R 311 40 1 00000000fffffff9 1
BOOT_AW 322 44 1 00 2
BOOT_W 322 0000007300000073 f0 1
BOOT_B 324 1
BOOT_DONE 336
"""


def test_waited_word_uses_the_initial_store_and_signature():
    result = verify(TRACE, WORDS, data_latency=32)
    assert [(row["type"], row["address"], row["word"]) for row in result["transactions"]] == [
        ("store", 0x40, 0xFFFFFFF9), ("load", 0x40, 0xFFFFFFF9), ("store", 0x44, 115)
    ]


@pytest.mark.parametrize(("old", "new", "reason"), [
    ("BOOT_R 311 40", "BOOT_R 310 40", "data response delay"),
    ("00000000fffffff9 1", "00000001fffffff9 1", "oracle memory"),
    ("0000007300000073 f0", "0000007300000073 0f", "store byte mask"),
])
def test_bad_delayed_transactions_refused(old, new, reason):
    with pytest.raises(ValueError, match=reason):
        verify(TRACE.replace(old, new), WORDS, data_latency=32)
