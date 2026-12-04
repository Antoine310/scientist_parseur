"""Source-level FLUSH_WB path oracle with explicit one-hot-zero dispatch."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

SITES = {
    1052: (None, "step"),
    1063: (0, "step"),
    1073: (1, "step"),
    1078: (2, None),
    1082: (3, None),
    1086: (4, None),
    1099: (6, "pending"),
    1102: (6, "not_pending"),
}
DISPATCH = ("ebrk_insn_i", "ecall_insn_i", "mret_insn_i", "uret_insn_i",
            "dret_insn_i", "csr_status_i", "wfi_i", "fencei_insn_i")
PREFIX = ("data_err_q", "is_fetch_failed_i", "illegal_insn_q")


def observed_next(label, data, fetch, illegal, pending, step, mode):
    if data or fetch:
        return 5
    stepping = step and not mode
    if illegal or label in (0, 1):
        return 12 if stepping else 5
    if label in (2, 3, 4):
        return 10
    if label == 6:
        return 12 if pending else 3
    return 5


def physical_observations():
    for label in (-1, *range(8)):
        pattern = 0 if label < 0 else 1 << label
        for mask in range(64):
            sample = tuple((mask >> i) & 1 for i in range(6))
            yield (pattern, mask, 9, *sample, observed_next(label, *sample))
