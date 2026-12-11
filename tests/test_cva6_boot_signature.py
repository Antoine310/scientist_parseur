import pytest

from scripts.oracle_core_boot_pr203 import PROGRAMS
from scripts.oracle_cva6_boot_signature import check_mutated_write, verify

TRACE = """BOOT_AR 4 80000000 0 03 3 1
BOOT_R 5 80000000 0 ffd0011300700093 0
BOOT_R 6 80000008 0 04302023002081b3 0
BOOT_R 7 80000010 0 000000130000006f 0
BOOT_R 8 80000018 0 0000001300000013 1
BOOT_AW 10 40 1 00 2
BOOT_W 11 1234567800000004 0f 1
BOOT_B 12 1
BOOT_DONE 24
"""
WORDS = PROGRAMS["add_subtract_immediate"]


def test_native_axi_signature_checks_visible_bytes_only():
    result = verify(TRACE, WORDS)
    assert result["store_bytes"] == [[64, 4], [65, 0], [66, 0], [67, 0]]
    assert result["read_beats"] == 4
    assert check_mutated_write(TRACE, WORDS) == "sampled_write_byte_perturbation_refused"


@pytest.mark.parametrize(("old", "new", "reason"), [
    ("BOOT_AW 10 40", "BOOT_AW 10 41", "write address"),
    ("BOOT_R 6 80000008 0", "BOOT_R 6 80000008 1", "read response association"),
    ("BOOT_DONE 24", "BOOT_DONE 25", "store cycle ordering"),
])
def test_bad_axi_receipts_are_distinct(old, new, reason):
    with pytest.raises(ValueError, match=reason):
        verify(TRACE.replace(old, new), WORDS)


@pytest.mark.parametrize("gap", [0, 3])
def test_multibeat_fetch_cadence_keeps_the_signature(gap):
    from scripts.oracle_cva6_axi_fetch_gap import verify as verify_gap

    rows = []
    for line in TRACE.splitlines():
        tag, cycle, *fields = line.split()
        cycle = int(cycle)
        shift = (cycle - 5) * gap if tag == "BOOT_R" else (3 * gap if cycle >= 10 else 0)
        rows.append(" ".join((tag, str(cycle + shift), *fields)))
    trace = "\n".join(rows)
    assert verify_gap(trace, WORDS, gap=gap)["store_bytes"][0] == [64, 4]
    with pytest.raises(ValueError, match="fetch beat cadence"):
        verify_gap(trace, WORDS, gap=3 - gap)
