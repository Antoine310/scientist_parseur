"""Frozen source census for instance parameter guards of controller writers."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

GROUPS = {
    717: ("COREV_PULP", (729, 760, 769, 783, 787, 791, 799, 805, 807, 818, 829, 831,
                         838, 840, 867, 872, 877, 882, 887)),
    952: ("COREV_CLUSTER", (958,)),
    992: ("COREV_CLUSTER", (1004, 1008)),
}
DECLARATION_LINES = {
    "COREV_PULP": (1116, 515, 36),
    "COREV_CLUSTER": (1115, 514, 35),
}
# (case state, final next state) with debug_req, instr_valid and id_ready high
# and other stimuli at zero. The parameter configurations are separate.
PROBES = {(0, 0): ((15, 15), (6, 6), (7, 7)),
          (1, 1): ((15, 13), (6, 5), (7, 6))}


def expected_blockers(early_line, later_line):
    return [[side, site, line, param] for side, site in (("early", early_line), ("later", later_line))
            for line, (param, writers) in GROUPS.items() if site in writers]
