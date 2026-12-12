import re

from scripts.prepare_heldout_rtl_views import DATA, load, packet_views


def test_holdout_has_frozen_independent_types_and_exact_labels():
    tasks = load(DATA / "questions.json")["tasks"]
    gold = load(DATA / "gold.json")["answers"]
    assert len(tasks) == len(gold) == 8
    assert {row["id"] for row in tasks} == gold.keys()
    for task in tasks:
        goal = gold[task["id"]]
        answer = goal["answer"]
        expected = {"integer": int, "boolean": bool}[task["kind"]]
        assert answer is None or type(answer) is expected
        assert bool(goal["support"]) == (answer is not None)
        prefix = {"prim_packer": "P", "prim_count": "C"}[task["design"]]
        assert all(group and all(re.fullmatch(rf"{prefix}:[1-9]\d*", label) for label in group)
                   for group in goal["support"])


def test_refused_view_has_no_fictitious_writer_or_source_anchors():
    views = packet_views("prim_count", "C", ["cnt_o"], None)
    for view, labels in views.values():
        assert view == {"status": "index_refused", "reason": "unproven_generate_instance_scope"}
        assert labels == []
