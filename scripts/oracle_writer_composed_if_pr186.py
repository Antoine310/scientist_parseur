"""Independent DBG_FLUSH truth table read from the pinned controller."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

SITES = {1247: True, 1251: False}
INNER_NAMES = ("debug_mode_q", "trigger_match_i", "ebrk_force_debug_mode", "ebrk_insn_i",
               "data_load_event_i", "debug_req_entry_q")
OUTER_NAME = "data_err_i"
CONTROL_INPUTS = (OUTER_NAME, *INNER_NAMES)


def inner_truth(values):
    mode, trigger, ebreak_mode, ebreak, load_event, request = (values[n] for n in INNER_NAMES)
    # Equivalent condition, expressed as its false family.
    return int(not (mode == trigger == load_event == request == 0 and not (ebreak_mode and ebreak)))


def next_state(values):
    if values[OUTER_NAME]:
        return 9
    return 11 if inner_truth(values) else 12


def physical_observations():
    for mask in range(1 << len(CONTROL_INPUTS)):
        bits = tuple((mask >> i) & 1 for i in range(len(CONTROL_INPUTS)))
        values = dict(zip(CONTROL_INPUTS, bits))
        yield (mask, 13, *bits, values[OUTER_NAME], next_state(values))
