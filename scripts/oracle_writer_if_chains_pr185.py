"""Independent source oracle for bounded sequences of scalar control reads."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

# Late write, enum code, and (source line, name, taken Boolean arm) in order.
SITES = {
    381: (2, ((379, "wake_from_sleep_o", 1), (380, "debug_req_pending", 1))),
    384: (2, ((379, "wake_from_sleep_o", 1), (380, "debug_req_pending", 0))),
    460: (5, ((432, "branch_taken_ex_i", 0), (447, "data_err_i", 1))),
    478: (5, ((432, "branch_taken_ex_i", 0), (447, "data_err_i", 0), (464, "is_fetch_failed_i", 1))),
    925: (8, ((910, "data_err_i", 0), (923, "ex_valid_i", 1))),
}

# selector, irq wakeup, debug request, branch taken, data error,
# fetch failed, EX valid, observed wakeup, debug pending, data ack,
# CSR save IF, observed next state.
PROBES = (
    (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2),
    (2, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 4),
    (2, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 12),
    (5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5),
    (5, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 5),
    (5, 0, 0, 0, 1, 1, 0, 0, 0, 1, 0, 9),
    (5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 9),
    (8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8),
    (8, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 9),
    (8, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 9),
)


def verdict_fingerprint():
    return fingerprint([[285, n, code, [list(g) for g in guards]] for n, (code, guards) in SITES.items()])
