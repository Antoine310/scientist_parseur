"""Directed source oracle for local blocking-write order in DECODE."""
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint

# Only values read by the model are set. Unlisted controls begin at zero in
# the abstract fixture, except instruction valid and ready.
BASE = {"instr_valid_i": 1, "id_ready_i": 1}

# Label, overrides, and exact (source line, enum encoding) write sequence.
PROBES = (
    ("no_instruction", {"instr_valid_i": 0, "debug_single_step_i": 1, "fencei_insn_i": 1}, ((285, 5),)),
    ("branch_masks_faults", {"branch_taken_ex_i": 1, "data_err_i": 1, "is_fetch_failed_i": 1, "debug_single_step_i": 1, "fencei_insn_i": 1}, ((285, 5),)),
    ("data_fault", {"data_err_i": 1, "is_fetch_failed_i": 1, "debug_single_step_i": 1, "fencei_insn_i": 1}, ((285, 5), (460, 9))),
    ("fetch_fault", {"is_fetch_failed_i": 1, "debug_single_step_i": 1, "fencei_insn_i": 1}, ((285, 5), (478, 9))),
    ("debug_request", {"debug_req_pending": 1, "debug_single_step_i": 1, "fencei_insn_i": 1}, ((285, 5), (497, 13))),
    ("irq", {"irq_req_ctrl_i": 1}, ((285, 5),)),
    ("illegal_stall", {"illegal_insn_i": 1, "id_ready_i": 0, "debug_single_step_i": 1}, ((285, 5), (535, 5))),
    ("illegal_step", {"illegal_insn_i": 1, "ecall_insn_i": 1, "debug_single_step_i": 1}, ((285, 5), (535, 8), (681, 8))),
    ("ebreak_debug_mode", {"ebrk_insn_i": 1, "debug_mode_q": 1, "debug_single_step_i": 1}, ((285, 5), (562, 13))),
    ("ebreak_forced", {"ebrk_insn_i": 1, "ebrk_force_debug_mode": 1}, ((285, 5), (566, 13))),
    ("ebreak_normal", {"ebrk_insn_i": 1}, ((285, 5), (569, 8))),
    ("ebreak_normal_step", {"ebrk_insn_i": 1, "debug_single_step_i": 1}, ((285, 5), (569, 8), (686, 8))),
    ("wfi", {"wfi_active": 1}, ((285, 5), (577, 8))),
    ("ecall", {"ecall_insn_i": 1}, ((285, 5), (583, 8))),
    ("ecall_step", {"ecall_insn_i": 1, "debug_single_step_i": 1}, ((285, 5), (583, 8), (681, 8))),
    ("fence", {"fencei_insn_i": 1}, ((285, 5), (589, 8))),
    ("fence_step", {"fencei_insn_i": 1, "debug_single_step_i": 1}, ((285, 5), (589, 8), (701, 13))),
    ("xret", {"mret_insn_i": 1}, ((285, 5), (595, 8))),
    ("xret_step", {"mret_insn_i": 1, "debug_single_step_i": 1}, ((285, 5), (595, 8), (691, 8))),
    ("csr_stall", {"csr_status_i": 1, "id_ready_i": 0, "debug_single_step_i": 1}, ((285, 5), (601, 5))),
    ("csr_ready", {"csr_status_i": 1}, ((285, 5), (603, 8))),
    ("event_load", {"data_load_event_i": 1}, ((285, 5), (614, 7))),
    ("hwloop_body", {"is_hwlp_body": 1}, ((285, 5), (627, 15))),
    ("hwloop_boundary", {"is_hwlp_body": 1, "hwlp_end1_eq_pc_plus4": 1}, ((285, 5), (627, 5))),
    ("branch_step", {"branch_in_id": 1, "debug_single_step_i": 1}, ((285, 5), (696, 14))),
)

# Archived actual RTL probes by source contract and zero-based row index.
# Only final value is matched. The writer sequence is a model output.
RTL_COMPARISONS = {
    "fence": (192, 4), "fence_step": (192, 5), "ecall": (192, 0), "ecall_step": (192, 1),
    "xret": (192, 2), "xret_step": (192, 3), "debug_request": (192, 7),
    "branch_masks_faults": (192, 10), "fetch_fault": (192, 8), "data_fault": (192, 9),
    "illegal_stall": (193, 0), "illegal_step": (193, 2),
    "ebreak_normal": (193, 3), "ebreak_normal_step": (193, 4), "ebreak_debug_mode": (193, 5),
    "csr_stall": (193, 6), "csr_ready": (193, 7), "event_load": (193, 10),
    "no_instruction": (192, 11),
}


def verify(ast, context, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    by_path = {r["ast_path"]: r["source"]["line"]
               for g in context["targets"] for r in g["observed_direct_sites"]}
    rows = {r["probe"]: r for r in report["items"]}
    confirmed, last = [], set()
    for tag, overrides, expected in PROBES:
        row = rows.pop(tag)
        assert row["status"] == "modeled"
        modeled = tuple((by_path[x["ast_path"]], x["enum_value"]) for x in row["trace"])
        assert modeled == expected
        inputs = {n.rsplit(".", 1)[-1]: v for n, v in row["values"].items()}
        assert inputs == {n: ({**BASE, **overrides}).get(n, 0) for n in inputs}
        for item, (line, _) in zip(row["trace"], modeled, strict=True):
            raw = dereference(ast, item["ast_path"])
            assert raw["source_line_start"] == line and raw["isNonBlocking"] is False
        confirmed.append([tag, [list(x) for x in modeled]])
        last.add(modeled[-1][0])
    assert rows == {"overlapping_labels": {"probe": "overlapping_labels", "status": "outside_contract",
                                         "reason": "local_last_multiple_true_case_labels"}}
    assert report["selector_value"] == 5 and report["direct_writer_count"] == 21
    assert len(last) == 21 and sum(len(seq) for _, seq in confirmed) == 52
    assert fingerprint(confirmed) == "b5b14c8a9c346b6caf79ad03b46a910d1eefcc56ad693a06b2a3abf3f9c5f151"
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert report["cpu_reachability"] == report["timing"] == "not_proven"
    return {"model_scenarios": len(confirmed), "models_refused": 1, "last_writers": len(last),
            "model_write_steps": 52, "sequence_sha256": fingerprint(confirmed)}


def verify_rtl_correspondence(observations):
    expected = {name: (drives, trace[-1][1]) for name, drives, trace in PROBES}
    comparisons = []
    for name, (contract, index) in RTL_COMPARISONS.items():
        overrides, result = expected[name]
        r = observations[contract][index]
        if contract == 192:
            fail, error, branch, valid, ready, step, request, instruction, next_state, _ = r
            observed = {"is_fetch_failed_i": fail, "data_err_i": error, "branch_taken_ex_i": branch,
                        "instr_valid_i": valid, "id_ready_i": ready, "debug_single_step_i": step,
                        "debug_req_pending": request, "ecall_insn_i": int(instruction == 1),
                        "mret_insn_i": int(instruction == 2), "fencei_insn_i": int(instruction == 3)}
        else:
            illegal, event, instruction, mode, ready, step, next_state, _ = r
            observed = {"illegal_insn_i": illegal, "data_load_event_i": event,
                        "ecall_insn_i": int(instruction == 1), "ebrk_insn_i": int(instruction == 2),
                        "csr_status_i": int(instruction == 3), "debug_mode_q": mode,
                        "id_ready_i": ready, "debug_single_step_i": step}
        bound = {**BASE, **overrides}
        assert all(bound.get(n, 0) == v for n, v in observed.items()), (name, observed, bound)
        assert next_state == result
        comparisons.append({"probe": name, "contract": contract, "row": index, "next_state": next_state})
    return comparisons
