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


def verify(design, ast, contexts, previous, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    from scripts.oracle_writer_case_guards_pr182 import TARGET

    paths = {r["ast_path"]: r["source"]["line"]
             for group in contexts["targets"] for r in group["observed_direct_sites"]}
    outstanding = {(r["target"], r["early_ast_path"], r["later_ast_path"]): r
                   for r in previous["items"] if "reason" in r}
    known, rows_checked, refusals = [], 0, 0
    for row in report["items"]:
        target, early, later = (row[k] for k in ("target", "early_ast_path", "later_ast_path"))
        prior = outstanding.pop((target, early, later))
        for key in ("prior_refusal", "nested_if_refusal", "guard_refusals"):
            assert row[key] == prior[key]
        assert row["if_chain_refusal"] == prior["reason"]
        a, b = paths[early], paths[later]
        if a != 285 or b not in SITES:
            assert row["reason"] == "writer_composed_if_requires_two_conditional_sites" and "candidate" not in row
            refusals += 1
            continue
        model = row["candidate"]
        assert target == TARGET and "reason" not in row and model["selector_values"] == [13]
        assert model["case_selector_width"] == 5
        case = model["case_ast_path"]
        assert dereference(ast, case)["source_line_start"] == 330
        assert model["case_selector"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
        label, = model["case_label_ast_paths"]
        assert dereference(ast, label)["symbol"].split(" ", 1)[1] == "DBG_FLUSH"
        outer, inner = model["ordered_reads"]
        base = TARGET.rsplit(".", 1)[0] + "."
        outer_name, = [atom["signal"] for atom in outer["inputs"]]
        assert outer_name == base + OUTER_NAME
        assert outer["output_by_input_mask"] == "01" and outer["required_value"] == 0
        assert dereference(ast, outer["condition_ast_path"])["source_line_start"] == 1230
        assert dereference(ast, inner["condition_ast_path"])["source_line_start"] == 1241
        names = [name["signal"].removeprefix(base) for name in inner["inputs"]]
        assert set(names) == set(INNER_NAMES) and len(names) == len(INNER_NAMES)
        assert bool(inner["required_value"]) == SITES[b]
        chosen = []
        for mask, value in enumerate(inner["output_by_input_mask"]):
            env = {name: (mask >> i) & 1 for i, name in enumerate(names)}
            assert value == str(inner_truth(env))
            if bool(int(value)) == SITES[b]:
                chosen.append(mask)
        assert len(inner["output_by_input_mask"]) == 64
        assert model["match_masks_at_reads"] == [[0], chosen]
        assert len(chosen) == (61 if SITES[b] else 3)
        rows_checked += 2 * len(inner["output_by_input_mask"])
        known.append([a, b, 13, names, chosen])
    assert not outstanding
    assert (report["qualified"], report["unresolved"]) == (len(known), refusals)
    assert report["refusals_by_reason"] == ({"writer_composed_if_requires_two_conditional_sites": refusals}
                                            if refusals else {})
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    assert (len(known), refusals, rows_checked) == ((2, 94, 256) if design == "core" else (0, 0, 0))
    return {"qualified": len(known), "unresolved": refusals, "binary_valuations": rows_checked,
            "verdict_sha256": fingerprint(known)}
