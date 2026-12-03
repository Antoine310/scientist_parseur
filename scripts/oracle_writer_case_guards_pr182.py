"""Frozen controller guard oracle, transcribed from the pinned RTL source.

The enum labels and line numbers come from the package declaration and the
controller's outer case. This module does not import the guard producer.
"""
from pathlib import PurePath

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

CONTROLLER = "cv32e40p_controller.sv"
TARGET = "cv32e40p_core.id_stage_i.controller_i.ctrl_fsm_ns"
ENUM_NAMES = (
    "RESET", "BOOT_SET", "SLEEP", "WAIT_SLEEP", "FIRST_FETCH", "DECODE",
    "IRQ_FLUSH_ELW", "ELW_EXE", "FLUSH_EX", "FLUSH_WB", "XRET_JUMP",
    "DBG_TAKEN_ID", "DBG_TAKEN_IF", "DBG_FLUSH", "DBG_WAIT_BRANCH", "DECODE_HWLOOP",
)
ARM_NAMES = (
    "RESET", "BOOT_SET", "WAIT_SLEEP", "SLEEP", "FIRST_FETCH", "DECODE",
    "DECODE_HWLOOP", "FLUSH_EX", "IRQ_FLUSH_ELW", "ELW_EXE", "FLUSH_WB",
    "XRET_JUMP", "DBG_WAIT_BRANCH", "DBG_TAKEN_ID", "DBG_TAKEN_IF", "DBG_FLUSH",
)
# Site eligibility from the source structure. The default arm is separate from
# the unguarded initial assignment at line 285.
SITE_ARM = {
    364: "WAIT_SLEEP", 396: "FIRST_FETCH", 1022: "FLUSH_WB", 1121: "XRET_JUMP",
    1163: "DBG_WAIT_BRANCH", 1196: "DBG_TAKEN_ID", 1215: "DBG_TAKEN_IF", 1260: None,
}
# Independently read the expressions assigned under the zero-input observation
# scenario, including the default branch. The other nine legal codes still
# have an observed value, but no next-value oracle in this experiment.
NEXT_STATE = {
    "WAIT_SLEEP": "SLEEP", "FIRST_FETCH": "DECODE", "FLUSH_WB": "DECODE",
    "XRET_JUMP": "DECODE", "DBG_WAIT_BRANCH": "DBG_FLUSH", "DBG_TAKEN_ID": "DECODE",
    "DBG_TAKEN_IF": "DECODE",
}


def selector_values(line):
    arm = SITE_ARM[line]
    return [ENUM_NAMES.index(arm)] if arm else list(range(16, 32))


def expected_observations():
    checked = {ENUM_NAMES.index(s): ENUM_NAMES.index(t) for s, t in NEXT_STATE.items()}
    checked.update({i: ENUM_NAMES.index("RESET") for i in selector_values(1260)})
    return checked
