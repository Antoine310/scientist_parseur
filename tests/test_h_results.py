import pytest

from scripts.h_results import adapter, diagnostic, paired


def row(family, exact):
    return dict(family=family, null_array=False, distinct_finals=False, missing=0, extra=0, exact=exact, trace=exact, terminal=exact,
                justified=False, complete_support=exact, status="answered",
                transport="response", input_tokens=8, output_tokens=2,
                cost_nusd=18000, generation_ns=100)


def test_paired_configurations_cancel_within_family():
    base = {0: row("a", True), 1: row("a", False), 2: row("b", False)}
    alt = {0: row("a", False), 1: row("a", True), 2: row("b", True)}
    data = paired(alt, base)
    assert (data["wins"], data["losses"], data["exact"]) == (2, 1, 2)
    assert (data["better"], data["worse"], data["families"]) == (1, 0, 2)
    assert data["family_exact_rate"] == .75
    assert data["total_tokens"] == 30 and data["cost_nusd"] == 54000


def test_unanswered_is_charged():
    trial = dict(row("a", False), status="missing", transport="budget_exceeded")
    data = paired({0: trial}, {0: row("a", True)})
    assert data["missing"] == data["truncated"] == data["losses"] == 1
    assert data["cost_nusd"] == 18000 and not data["exact"]


@pytest.mark.parametrize("other", [{}, {1: row("a", True)}, {0: row("b", False)}])
def test_unpaired(other):
    with pytest.raises(ValueError):
        paired({0: row("a", False)}, other)


def test_no_live_transport():
    api = adapter("gpt-6.1-terra")
    with pytest.raises(ValueError, match="offline"):
        api.send(api.prepare("toy"))


def test_diagnostic_never_overrides_strict_grade():
    from scripts.h_score import grade

    task = dict(initial=None, id="t", steps=[dict(a=0, b=0, d=0)])
    oracle = dict(table=[x//64 for x in range(1024)], answers={"t": {"support": [1]}})
    raw = b'{"trace":[null],"witnesses":[1,2],"support":[1]}'
    score = grade(task, oracle, raw, 1)
    assert score["status"] == "invalid" and not score["exact"]
    assert diagnostic(task, oracle, raw, "invalid") == (True, True)
    assert diagnostic(task, oracle, raw.replace(b"1,2", b"1,1"), "invalid") == (True, False)
    assert diagnostic(task, oracle, raw.replace(b"[null]", b"null"), "invalid") == (False, False)
