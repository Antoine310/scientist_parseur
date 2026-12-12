import json
from pathlib import Path

from scripts.prepare_opentitan_arbiter_tasks import lexical_selection, questions, render_source


def test_search_keeps_source_lines_and_discloses_gaps():
    lines = ["before", "line two", "line three", "assign gnt_o = ready_i;",
             "line five", "line six", "line seven", "line eight"]
    visible = lexical_selection(lines)
    assert visible == [2, 3, 4, 5, 6]
    context = render_source({"test.sv": lines}, {"test.sv": visible})
    assert "4: assign gnt_o = ready_i;" in context
    assert "[lines 1-1 omitted]" in context and "[lines 7-8 omitted]" in context


def test_predeclared_task_strata_and_availability():
    tasks = questions()
    datadir = Path(__file__).resolve().parents[1] / "benchmarks"
    gold = json.loads((datadir / "opentitan_arbiter_answers.json").read_bytes())["answers"]
    assert {row["id"] for row in tasks} == gold.keys()
    assert sum(row["task"] == "common" for row in tasks) == 4
    for row in tasks:
        expected = gold[row["id"]]
        for mode, forbidden in (("rtl", "evidence_only"), ("evidence", "rtl_only")):
            assert (expected[mode]["answer"] is None) == (row["task"] in (forbidden, "unavailable"))
