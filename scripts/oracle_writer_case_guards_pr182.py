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


def verify(design, ast, contexts, relations, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    paths = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    universe = set()
    for group in relations["targets"]:
        for pair in group["pairs"]:
            if pair["relation"] == "ordered_statement_list_if_both_execute":
                first, second = pair["first_ast_path"], pair["second_ast_path"]
                early = pair["evidence_ast_path"]
                universe.add((group["target"], early, second if first == early else first))
    accepted, refusals = [], 0
    for row in report["items"]:
        target, early, later = row["target"], row["early_ast_path"], row["later_ast_path"]
        universe.remove((target, early, later))
        a, b = [paths[p]["source"] for p in (early, later)]
        qualifies = (target == TARGET and PurePath(a["file"]).name == PurePath(b["file"]).name == CONTROLLER
                     and a["line"] == 285 and b["line"] in SITE_ARM)
        if not qualifies:
            assert row["reason"] == "writer_case_requires_one_case_guard" and "candidate" not in row
            refusals += 1
            continue
        admission = row["candidate"]
        assert "reason" not in row
        control = report["cases"][admission["case_ast_path"]]
        enum = dereference(ast, control["enum_declaration_ast_path"])
        case = dereference(ast, control["case_ast_path"])
        assert case["condition"] == "Normal" and case["source_line_start"] == 330
        assert control["selector_ast_path"] == control["case_ast_path"] + "/expr"
        assert control["selector"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
        assert case["expr"]["symbol"].split(" ", 1)[1] == "ctrl_fsm_cs"
        assert control["enum_type"] == "cv32e40p_pkg::ctrl_state_e"
        assert enum["baseType"] == "logic[4:0]" and control["width"] == 5
        assert tuple(e["name"] for e in enum["members"]) == ENUM_NAMES
        assert tuple(int(e["value"].split("'b")[1], 2) for e in enum["members"]) == tuple(range(16))
        assert tuple(a["expressions"][0]["symbol"].split(" ")[1] for a in case["items"]) == ARM_NAMES
        assert len(control["labels_by_item"]) == len(ARM_NAMES)
        assert control["default_values"] == list(range(16, 32))
        for index, (arm, name) in enumerate(zip(control["labels_by_item"], ARM_NAMES)):
            label, = arm
            assert label["value"] == ENUM_NAMES.index(name)
            assert label["ast_path"] == control["case_ast_path"] + f"/items/{index}/expressions/0"
            assert dereference(ast, label["ast_path"])["symbol"] == case["items"][index]["expressions"][0]["symbol"]
        selected = SITE_ARM[b["line"]]
        index = ARM_NAMES.index(selected) if selected else None
        suffix = f"/items/{index}/stmt" if index is not None else "/defaultCase"
        assert admission["item_index"] == index
        assert admission["arm_ast_path"] == control["case_ast_path"] + suffix
        assert later.startswith(admission["arm_ast_path"] + "/body/list/")
        assert admission["selector_values"] == selector_values(b["line"])
        accepted.append([a["line"], b["line"], admission["selector_values"]])
    assert not universe and len(report["cases"]) == int(design == "core")
    if design == "core":
        assert len(accepted) == 8 and refusals == 194
        assert fingerprint(accepted) == "9acb4b1cf3ed692186b6b1d4e2b3ab1d6f3340545ecef93930318b4aa112b57f"
    else:
        assert design == "alu" and not accepted and not refusals
    assert (report["qualified"], report["unresolved"]) == (len(accepted), refusals)
    assert report["refusals_by_reason"] == ({"writer_case_requires_one_case_guard": refusals} if refusals else {})
    assert report["historical_graph_promoted"] is False and report["new_historical_edges"] == 0
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    return {"qualified": len(accepted), "unresolved": refusals,
            "selector_matches": sum(len(a[2]) for a in accepted), "verdict_sha256": fingerprint(accepted)}
