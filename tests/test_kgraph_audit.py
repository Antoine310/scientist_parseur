import pytest

from scripts.audit_kgraph import context, fidelity


def test_fidelity_rejects_graph_self_grading():
    rows = [dict(target=k, expected=v, graph_answer=v, grep_answer=v, graph_correct=True,
                 grep_correct=True) for k, v in [("fifo", ["macro_top", "plain_top"]),
                 ("sram_ctrl", []), ("dual_leaf", ["dup_top"]), ("ALU", ["vhdl_user"])]]
    doc = dict(cases=rows, summary=dict(cases=4, graph_correct=4, grep_correct=4))
    assert fidelity(doc)["graph_correct"] == 4
    rows[0].update(expected=[], graph_answer=[])
    with pytest.raises(ValueError, match="oracle"):
        fidelity(doc)


def test_distribution_and_aggregate_have_opposite_signs():
    rows = []
    for q, t, g, b in [
            ("who-instantiates", "leaf_00000", 90, 391), ("port-map", "leaf_00000", 300, 57),
            ("hierarchy", "top", 15519, 2397), ("find-signal-drivers", "y", 4172, 7754),
            ("impact", "leaf_00000", 164, 563), ("clock-domains", "<whole design>", 44, 0),
            ("who-instantiates", "leaf_00001", 90, 378), ("port-map", "leaf_00001", 300, 44),
            ("find-signal-drivers", "taps", 4207, 6099), ("impact", "leaf_00001", 164, 549),
            ("who-instantiates", "leaf_00002", 90, 378)]:
        rows.append(dict(question=q, target=t, graph_tokens=g, baseline_tokens=b, error=None,
                         graph_bytes=g*4, baseline_bytes=b*4, scored=b > 0, graph_empty=b == 0))
    doc = dict(rows=rows, tokenizer="heuristic(chars/4)", baseline_max_files=10,
               corpus=dict(files=200, bytes=39069, indexed_but_missing_on_disk=[]),
               summary=dict(questions=11, questions_scored=10, questions_excluded=1,
                            median_saved_pct=58.16, total_saved_pct=-34.85))
    assert len(context(doc)["losses"]) == 3
    rows[5]["scored"] = True
    with pytest.raises(ValueError, match="status"):
        context(doc)
