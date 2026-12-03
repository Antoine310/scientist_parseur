"""Outer case and one nested if, independently read from the pinned controller."""
from scripts.oracle_writer_case_guards_pr182 import ENUM_NAMES
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

# Ordered writer lines, outer arm, named scalar operands in source order, and
# the operand assignments that take this particular if or else arm.
OBSERVED = {
    (285, 338): ("RESET", ("fetch_enable_i",), ((1,),)),
    (285, 350): ("BOOT_SET", ("debug_req_pending",), ((1,),)),
    (285, 353): ("BOOT_SET", ("debug_req_pending",), ((0,),)),
    (285, 918): ("FLUSH_EX", ("data_err_i",), ((1,),)),
    (285, 1146): ("XRET_JUMP", ("debug_single_step_i", "debug_mode_q"), ((1, 0),)),
    (285, 1238): ("DBG_FLUSH", ("data_err_i",), ((1,),)),
    (1121, 1146): ("XRET_JUMP", ("debug_single_step_i", "debug_mode_q"), ((1, 0),)),
}
PARAMETER_PAIR = (285, 958)


def signature():
    return [[a, b, ENUM_NAMES.index(arm), list(names), [list(v) for v in accepted]]
            for (a, b), (arm, names, accepted) in OBSERVED.items()]


# state, fetch, debug request, data error, single step, debug mode, next state.
# Cases outside this grid remain open as dynamic observations.
PROBES = (
    (0, 0, 0, 0, 0, 0, 0),
    (0, 1, 0, 0, 0, 0, 1),
    (1, 0, 0, 0, 0, 0, 4),
    (1, 0, 1, 0, 0, 0, 12),
    (8, 0, 0, 0, 0, 0, 8),
    (8, 0, 0, 1, 0, 0, 9),
    (13, 0, 0, 0, 0, 0, 12),
    (13, 0, 0, 1, 0, 0, 9),
    (10, 0, 0, 0, 0, 0, 5),
    (10, 0, 0, 0, 0, 1, 5),
    (10, 0, 0, 0, 1, 0, 12),
    (10, 0, 0, 0, 1, 1, 5),
)
