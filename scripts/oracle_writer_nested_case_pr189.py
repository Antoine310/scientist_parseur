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


def verify(design, ast, contexts, catalog, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    from scripts.oracle_writer_case_guards_pr182 import TARGET

    paths = {r["ast_path"]: r["source"]["line"]
             for g in contexts["targets"] for r in g["observed_direct_sites"]}
    universe = {}
    for pair in catalog["items"]:
        if pair["semantic_status"] == "unresolved":
            early = pair["evidence_ast_path"]
            late = next(pair[k] for k in ("first_ast_path", "second_ast_path") if pair[k] != early)
            universe[pair["target"], early, late] = pair["semantic_receipts"]
    known, refusals = [], 0
    for row in report["items"]:
        target, early, later = (row[k] for k in ("target", "early_ast_path", "later_ast_path"))
        assert row["prior_receipts"] == universe.pop((target, early, later))
        a, b = paths[early], paths[later]
        if a not in (285, 1022) or b not in SITES:
            assert "reason" in row and "candidate" not in row
            refusals += 1
            continue
        model, (ordinal, terminal) = row["candidate"], SITES[b]
        assert target == TARGET and "reason" not in row and model["selector_values"] == [9]
        assert model["case_selector"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
        assert model["case_selector_width"] == 5
        label, = model["case_label_ast_paths"]
        assert dereference(ast, label)["symbol"].split(" ", 1)[1] == "FLUSH_WB"
        conditions = model["ordered_conditions"]
        assert len(conditions) == 3 + int(ordinal is not None) + int(terminal is not None)
        base = TARGET.rsplit(".", 1)[0] + "."
        for k, (guard, name, line) in enumerate(zip(conditions[:3], PREFIX, (1024, 1034, 1044), strict=True)):
            assert guard["kind"] == "if_guard" and guard["output_by_input_mask"] == "01"
            assert guard["required_value"] == int(k == 2 and ordinal is None)
            assert [v["signal"] for v in guard["inputs"]] == [base + name]
            assert dereference(ast, guard["condition_ast_path"])["source_line_start"] == line
        if ordinal is not None:
            dispatch = conditions[3]
            assert dispatch["kind"] == "one_hot_zero_dispatch"
            assert dispatch["domain_assumption"] == "at_most_one_true_label"
            assert dispatch["selected_item"] == ordinal and dispatch["required_mask"] == 1 << ordinal
            assert dereference(ast, dispatch["selector_ast_path"])["source_line_start"] == 1054
            assert [x["signal"] for x in dispatch["labels"]] == [base + n for n in DISPATCH]
            for label, name in zip(dispatch["labels"], DISPATCH, strict=True):
                assert dereference(ast, label["ast_path"])["symbol"].split(" ", 1)[1] == name
        if terminal is not None:
            final = conditions[-1]
            assert final["kind"] == "if_guard" and final["required_value"] == int(terminal != "not_pending")
            names = [entry["signal"].removeprefix(base) for entry in final["inputs"]]
            assert set(names) == ({"debug_single_step_i", "debug_mode_q"} if terminal == "step" else {"debug_req_pending"})
            outputs = final["output_by_input_mask"]
            assert len(outputs) == (4 if terminal == "step" else 2)
            for mask, bit in enumerate(outputs):
                env = {name: (mask >> i) & 1 for i, name in enumerate(names)}
                expected = env["debug_single_step_i"] and not env["debug_mode_q"] if terminal == "step" else env["debug_req_pending"]
                assert bit == str(int(expected))
        known.append([a, b, 9, ordinal, terminal])
    assert not universe and (report["qualified"], report["unresolved"]) == (len(known), refusals)
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    if design == "core":
        assert (len(known), refusals) == (16, 78)
        expected = [[early, later, 9, *shape] for early in (285, 1022) for later, shape in SITES.items()]
        assert sorted(known) == sorted(expected)
    else:
        assert design == "alu" and (len(known), refusals) == (0, 0)
    return {"qualified": len(known), "unresolved": refusals, "verdict_sha256": fingerprint(known)}
