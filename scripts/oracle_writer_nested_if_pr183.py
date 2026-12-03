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


def verify(design, ast, contexts, previous, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference
    from scripts.oracle_writer_case_guards_pr182 import ARM_NAMES, TARGET

    prior = {(r["target"], r["early_ast_path"], r["later_ast_path"]): r["reason"]
             for r in previous["items"] if "reason" in r}
    sources = {r["ast_path"]: r["source"]["line"]
               for g in contexts["targets"] for r in g["observed_direct_sites"]}
    models, counts = [], {}
    for item in report["items"]:
        target, early, later = (item[k] for k in ("target", "early_ast_path", "later_ast_path"))
        assert item["prior_refusal"] == prior.pop((target, early, later))
        a, b = sources[early], sources[later]
        if (a, b) not in OBSERVED:
            reason = ("constant_if_requires_instance_provenance" if (a, b) == PARAMETER_PAIR
                      else "writer_nested_if_requires_single_inner_control")
            assert item["reason"] == reason and "candidate" not in item
            counts[reason] = counts.get(reason, 0) + 1
            continue
        model = item["candidate"]
        assert target == TARGET and "reason" not in item
        name, leaves, selected = OBSERVED[a, b]
        outer = dereference(ast, model["case_ast_path"])
        assert outer["source_line_start"] == 330
        assert model["case_selector_ast_path"] == model["case_ast_path"] + "/expr"
        assert model["case_selector"] == TARGET.replace("ctrl_fsm_ns", "ctrl_fsm_cs")
        assert model["case_selector_width"] == 5
        assert model["selector_values"] == [ENUM_NAMES.index(name)]
        assert model["case_label_ast_paths"] == [
            model["case_ast_path"] + f"/items/{ARM_NAMES.index(name)}/expressions/0"]
        assert dereference(ast, model["case_label_ast_paths"][0])["symbol"].endswith(" " + name)
        assert later.startswith(model["condition_ast_path"].removesuffix("/conditions/0/expr")
                               + "/" + model["branch"] + "/")
        assert model["branch"] == ("ifFalse" if b == 353 else "ifTrue")
        positions = [t["signal"].rsplit(".", 1)[1] for t in model["inputs"]]
        assert sorted(positions) == sorted(leaves)
        observed, accepted = [], []
        for mask, bit in enumerate(model["if_value_by_input_mask"]):
            sample = tuple((mask >> positions.index(leaf)) & 1 for leaf in leaves)
            taken = sample in selected
            truth = not taken if b == 353 else taken
            assert bit == str(int(truth))
            if taken:
                observed.append(sample)
                accepted.append(mask)
        assert len(model["if_value_by_input_mask"]) == 2 ** len(leaves)
        assert model["selected_masks"] == accepted and tuple(sorted(observed)) == selected
        models.append([a, b, ENUM_NAMES.index(name), list(leaves), [list(v) for v in observed]])
    assert not prior
    assert report["refusals_by_reason"] == counts
    assert (report["qualified"], report["unresolved"]) == (len(models), sum(counts.values()))
    expected = (7, 187, "593666ad577845ddc855e16307d084330913af8a45c5f00380a22e81431104f1") if design == "core" else (0, 0, fingerprint([]))
    assert (len(models), sum(counts.values()), fingerprint(models)) == expected
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
    return {"qualified": len(models), "unresolved": sum(counts.values()),
            "verdict_sha256": fingerprint(models)}
