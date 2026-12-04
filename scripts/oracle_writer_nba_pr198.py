"""Independent expected read values, source sites and sampled values."""
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.oracle_writer_inventory_pr195 import TARGET

READS = (
    "branch_in_id", "branch_taken_ex_i", "csr_status_i", "data_err_i", "data_load_event_i",
    "debug_mode_q", "debug_req_pending", "debug_single_step_i", "dret_insn_i", "ebrk_force_debug_mode",
    "ebrk_insn_i", "ecall_insn_i", "fencei_insn_i", "hwlp_end0_eq_pc_plus4", "hwlp_end1_eq_pc_plus4",
    "id_ready_i", "illegal_insn_i", "instr_valid_i", "irq_req_ctrl_i", "is_fetch_failed_i",
    "is_hwlp_body", "jump_in_dec", "mret_insn_i", "trigger_match_i", "uret_insn_i", "wfi_active",
)

# Explicit high bits of the observed inputs in bench order, source line of the
# predicted last writer, and register value after the event. The last row
# shares the predicted D but has a different ready input and must be refused.
EXPECTED = (
    ("no_instruction", {"id_ready_i", "fencei_insn_i", "debug_single_step_i"}, 285, 5),
    ("fence", {"id_ready_i", "instr_valid_i", "fencei_insn_i"}, 589, 8),
    ("fence_step", {"id_ready_i", "instr_valid_i", "fencei_insn_i", "debug_single_step_i"}, 701, 13),
    ("data_fault", {"id_ready_i", "instr_valid_i", "fencei_insn_i", "debug_single_step_i",
                    "data_err_i", "is_fetch_failed_i"}, 460, 9),
    ("ecall", {"id_ready_i", "instr_valid_i", "ecall_insn_i"}, 583, 8),
    ("no_instruction", {"fencei_insn_i", "debug_single_step_i"}, None, 5),
)


def verify(ast, report, observations):
    prefix = TARGET.rsplit(".", 1)[0] + "."
    assert report["new_historical_edges"] == 0 and not report["trace_observed"]
    assert report["cpu_reachability"] == "not_proven"
    provenance = []
    for identifier, (item, observed, reference) in enumerate(zip(report["items"], observations, EXPECTED, strict=True)):
        probe, highs, line, result = reference
        assert item["sample"] == identifier == observed["sample"] and item["probe"] == probe == observed["probe"]
        assert (observed["reset_n"], observed["pre_q"], observed["pre_d"], observed["post_q"]) == (1, 5, result, result)
        assert observed["readings"] == {prefix + n: int(n in highs) for n in READS}
        if line is None:
            assert item == {"sample": identifier, "probe": probe, "status": "outside_contract",
                            "reason": "read_value_disagreement", "different_signals": [prefix + "id_ready_i"]}
        else:
            assert item["status"] == "matched" and item["matched_readings"] == len(READS)
            assert item["pre_d"] == item["post_q"] == result
            writer = dereference(ast, item["modeled_final_writer_ast_path"])
            nba = dereference(ast, item["sample_nba_ast_path"])
            assert writer["source_line_start"] == line and writer["isNonBlocking"] is False
            assert nba["source_line_start"] == 1449 and nba["isNonBlocking"] is True
        provenance.append([identifier, probe, line, result, sorted(highs)])
    return {"matched": 5, "refused": 1, "read_values_per_sample": len(READS),
            "comparison_sha256": fingerprint(provenance)}
