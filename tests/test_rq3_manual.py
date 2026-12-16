from collections import Counter
import json

import pytest

from scripts.rq3_cli_witness import MARKER, observe
from scripts.rq3_manual import SCHEMA, render, schedule, score


@pytest.fixture
def block():
    plan, refs = {}, {}
    for v in ("w4-0", "w4-1", "w8-0", "w8-1"):
        for q in "ABCD":
            key = v+"-"+q
            plan[key] = {"arms": {a: dict(question=key+a+"</script>") for a in "ABC"}}
            refs[v, q] = dict(value=None, cause="unknown_history", evidence=[1], writes=[],
                              load_trace=None, lines=2)
    return schedule(plan), refs


def journal(trials):
    raw = json.dumps(dict(value=None, cause="unknown_history", citations=[1], writes=[], load_trace=None))
    return dict(schema=SCHEMA, model="dummy", entries=[
        dict(id=row["id"], status="response", raw=raw) for _, _, row in trials])


def test_plan(block):
    trials, refs = block
    assert len({(key, arm) for key, arm, _ in trials}) == 48
    for start in range(0, 48, 16):
        group = trials[start:start+16]
        assert len({k for k, _, _ in group}) == 16
        assert sorted(Counter(a for _, a, _ in group).values()) == [5, 5, 6]
    page = render(trials)
    assert page.count("</script>") == 1 and "unknown_history" not in page
    result = score(trials, refs, journal(trials))
    assert not result["blind_qualified"] and not result["verified_model"]
    assert all(c["successes"]["joint"] == 16 for c in result["conditions"].values())


@pytest.mark.parametrize("kind", ["wrong_id", "repeat", "swap", "model", "extra", "empty",
                                  "size", "status", "more"])
def test_invalid_log(block, kind):
    trials, refs = block
    log = journal(trials)
    entries = log["entries"]
    if kind == "wrong_id":
        entries[0]["id"] = "x"
    if kind == "repeat":
        entries[1] = entries[0]
    if kind == "swap":
        entries.reverse()
    if kind == "model":
        log["model"] = " "
    if kind == "extra":
        entries[0]["expected"] = 1
    if kind == "empty":
        entries[0]["raw"] = " "
    if kind == "size":
        entries[0]["raw"] = "a"*65537
    if kind == "status":
        entries[0]["status"] = "missing"
    if kind == "more":
        entries.append(entries[0])
    with pytest.raises(ValueError):
        score(trials, refs, log)


def test_partial_preserves_failures(block):
    trials, refs = block
    log = journal(trials[:4])
    log["entries"][0]["raw"] = "```json\n{}\n```"
    log["entries"][1]["status"] = "budget_exceeded"
    log["entries"][2]["raw"] = "{}"
    result = score(trials, refs, log)
    assert [r["status"] for r in result["rows"][:5]] == [
        "invalid_json", "budget_exceeded", "invalid_schema", "scored", "missing"]
    assert sum(c["statuses"]["missing"] for c in result["conditions"].values()) == 44
    assert sum(c["successes"]["joint"] for c in result["conditions"].values()) == 1


def test_sink_requires_explicit_tool_list():
    request = dict(model="local-witness", input=[dict(role="user", content=[dict(text=MARKER)])])
    with pytest.raises(ValueError):
        observe(request)
    assert observe(dict(request, tools=[]))["zero_advertised_tools"]
    assert not observe(dict(request, tools=[dict(type="function", name="request_user_input")]))[
        "zero_advertised_tools"]
    with pytest.raises(ValueError):
        observe(dict(request, tools=[], input=[]))
