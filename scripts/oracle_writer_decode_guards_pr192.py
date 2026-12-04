"""Independent DECODE oracle, specialized from the pinned source guards."""
from collections import Counter
from itertools import product

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint
from scripts.oracle_writer_decode_pairs_pr191 import EARLY_CASE, LATE_CASE

FREE = (
    "jump_in_dec", "ebrk_insn_i", "wfi_active", "ecall_insn_i", "fencei_insn_i",
    "mret_insn_i", "uret_insn_i", "dret_insn_i", "csr_status_i", "data_load_event_i",
    "illegal_insn_i", "ebrk_force_debug_mode", "branch_in_id", "is_hwlp_body",
)

# Both sites enter the non-interrupting decode path and the later writer is
# inside the single-step branch after the id_ready test.
FIXED = {
    "branch_taken_ex_i": 0, "data_err_i": 0, "is_fetch_failed_i": 0, "instr_valid_i": 1,
    "debug_req_pending": 0, "trigger_match_i": 0, "debug_mode_q": 0, "irq_req_ctrl_i": 0,
    "debug_single_step_i": 1, "id_ready_i": 1,
}


def selected_lines(bits):
    (jump, ebreak, wfi, ecall, fence, mret, uret, dret, csr, load,
     illegal, force_debug, branch, in_loop) = bits
    first = [jump, ebreak, wfi, ecall, fence, mret or uret or dret, csr, load]
    second = [illegal or ecall, not force_debug and ebreak, mret or uret, branch]
    if sum(second) > 1 or (not illegal and sum(first) > 1):
        return None
    j = second.index(True) if any(second) else -1
    b, = [line for line, ordinal in LATE_CASE.items() if ordinal == j]
    if illegal:
        a = 535
    else:
        i = first.index(True) if any(first) else -1
        if i == 0:
            return None  # jump case has no early write in the population
        if i == 1:
            a = 566 if force_debug else 569
        elif i == 6:
            a = 603  # id_ready is true by the later path
        elif i == -1:
            if not in_loop:
                return None
            a = 627
        else:
            a, = [line for line, ordinal in EARLY_CASE.items() if ordinal == i]
    return a, b


def expected():
    counts = Counter()
    witnesses = {}
    for bits in product((0, 1), repeat=len(FREE)):
        pair = selected_lines(bits)
        if pair is not None:
            counts[pair] += 1
            witnesses.setdefault(pair, {**FIXED, **dict(zip(FREE, bits))})
    return counts, witnesses


# (fetch failure, data error, branch taken, instruction valid, ready, step,
#  request, dispatch stimulus, expected next state, expected data ack).
# Stimuli 0/1/2/3 are none, ecall, mret, fence.i.
PROBES = (
    (0, 0, 0, 1, 1, 0, 0, 1, 8, 0),
    (0, 0, 0, 1, 1, 1, 0, 1, 8, 0),
    (0, 0, 0, 1, 1, 0, 0, 2, 8, 0),
    (0, 0, 0, 1, 1, 1, 0, 2, 8, 0),
    (0, 0, 0, 1, 1, 0, 0, 3, 8, 0),
    (0, 0, 0, 1, 1, 1, 0, 3, 13, 0),
    (0, 0, 0, 1, 0, 1, 0, 3, 5, 0),
    (0, 0, 0, 1, 1, 1, 1, 3, 13, 0),
    (1, 0, 0, 1, 1, 1, 0, 3, 9, 0),
    (1, 1, 0, 1, 1, 1, 0, 3, 9, 1),
    (1, 1, 1, 1, 1, 1, 0, 3, 5, 0),
    (0, 0, 0, 0, 1, 1, 0, 3, 5, 0),
)


def verify(design, ast, contexts, previous, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    by_path = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    outstanding = {(r["target"], r["early_ast_path"], r["later_ast_path"]): r for r in previous["items"]}
    weights, _ = expected()
    facts, totals, new_excluded = [], Counter(), []
    for row in report["items"]:
        target, early, later = [row[k] for k in ("target", "early_ast_path", "later_ast_path")]
        receipt = outstanding.pop((target, early, later))
        a, b = [by_path[p]["source"]["line"] for p in (early, later)]
        assert row["projection_status"] == receipt["status"]
        if a == 285:
            assert row["status"] == "outside_contract" and row["reason"] == receipt["reason"]
        else:
            assert row["dispatch_model"] == receipt["model"]
            assert (row["early_arm"], row["later_arm"]) == (receipt["early_arm"], receipt["later_arm"])
            controls = {(c["condition_ast_path"], int(c["branch"] == "ifTrue"))
                        for p in (early, later) for c in by_path[p]["ancestry"]["controls"] if c["kind"] == "Conditional"}
            assert set(map(tuple, row["required_if_guards"])) == controls
            assert dereference(ast, row["outer_case_ast_path"])["source_line_start"] == 330
            assert row["guard_valuations"] == weights[a, b]
            if weights[a, b]:
                assert row["status"] == "model_witness"
                names = {name.rsplit(".", 1)[-1]: v for name, v in row["witness"].items()}
                assert set(names) == {*FREE, *FIXED} and set(names.values()) <= {0, 1}
                assert {n: names[n] for n in FIXED} == FIXED
                assert selected_lines(tuple(names[n] for n in FREE)) == (a, b)
            else:
                assert row["status"] == "incompatible_under_premises" and row["witness"] is None
                if receipt["status"] != "incompatible_under_premises":
                    new_excluded.append([a, b])
            facts.append([target, early, later, row["guard_valuations"]])
        totals[row["status"]] += 1
    assert not outstanding and totals == report["counts"]
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("priority", "cpu_reachability", "timing"))
    assert report["premises"] == ["defined_binary_values", "all_modeled_signal_values_fixed_at_recorded_reads",
                                  "at_most_one_true_label_per_evaluated_case"]
    if design == "core":
        assert totals == {"outside_contract": 18, "model_witness": 18, "incompatible_under_premises": 42}
        assert len(report["input_axes"]) == 24 and len(report["if_models"]) == 13
        assert sorted(new_excluded) == [[562,686],[562,696],[562,701],[566,686],
                                        [569,696],[569,701],[601,696],[601,701]]
        assert sum(r[3] for r in facts) == 846
    else:
        assert design == "alu" and not totals and not report["input_axes"]
    return {"counts": dict(totals), "model_witness_valuations": sum(r[3] for r in facts),
            "new_incompatibilities": len(new_excluded), "examined_sha256": fingerprint(facts)}
