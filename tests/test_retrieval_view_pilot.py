from scripts.run_retrieval_view_pilot import DATA, MODES, UNITS, load, retrieve


def test_retrieval_is_literal_deduplicated_and_explicitly_bounded():
    lines = ["prefix", "valid", "post", "not_valid", "other", "x.valid", "tail", "ignored"]
    assert retrieve(lines, ["valid"]) == [0, 1, 2, 4, 5, 6]
    assert retrieve(lines, ["missing"]) == []


def test_distinct_closed_question_population_and_answer_types():
    tasks = load(DATA / "questions.json")
    gold = load(DATA / "gold.json")
    assert len(tasks) == len(gold) == len({row["id"] for row in tasks}) == 6
    assert {row["unit"] for row in tasks} == UNITS.keys()
    assert MODES == ("raw", "text", "index", "semantic")
    for task in tasks:
        goal = gold[task["id"]]
        answer = goal["answer"]
        kind = {"integer": int, "boolean": bool}[task["kind"]]
        assert answer is None or type(answer) is kind
        assert bool(goal["support"]) == (answer is not None)
