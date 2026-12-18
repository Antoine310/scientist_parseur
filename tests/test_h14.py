import json

import pytest

from scripts.h14_audit import audit
from scripts.h14_unfiltered import BASE, FILES, SCOPE, contexts, project


def sample():
    files = {f: ["wire rare;"] for f in FILES.values()}
    data = dict(schema="test", configuration_id="test", files=list(files),
                facts={}, decisions={}, items=[])
    for owner, code in SCOPE.items():
        pt = [data["files"].index(FILES[code]), 1, 1]
        data["facts"][owner] = {"1": dict(instance=owner, slot=1, span=[pt, pt],
                                          guards=[], rhs=["unrelated"])}
        data["decisions"][owner] = {"1": {"status": "refused"}}
        data["items"].append(dict(parent=owner, source=pt, status="excluded"))
    return files, data


def test_reverse_and_refusals():
    files, data = sample()
    arms = contexts(files, data)
    assert "unrelated" in arms["E"] and "wire rare" not in arms["E"]
    assert arms["E"].count("refused") == arms["E"].count("excluded") == 3
    audit(files, data, arms["E"])
    with pytest.raises(ValueError, match="decisions"):
        audit(files, data, arms["E"].replace("refused", "accepted", 1))


def test_external_and_unlocated():
    _, data = sample()
    data["items"].append(dict(parent="outside", source=[3, 10, 4]))
    assert len(project(data)["items"]) == 3
    data["items"][0]["source"] = None
    assert project(data)["items"][0]["source"] is None
    data["items"][-1]["source"][0] = 0
    with pytest.raises(ValueError, match="unexpected port owner"):
        project(data)


def test_wrong_owner():
    _, data = sample()
    data["facts"]["other"] = data["facts"][next(iter(SCOPE))]
    with pytest.raises(ValueError, match="unexpected fact owner"):
        project(data)


def test_frozen_plan():
    root = BASE.parent/"h14"
    plan = json.loads((root/"plan.json").read_bytes())
    rows = plan["prompts"]
    assert [(r["i"], r["a"]) for r in rows] == [(i, a) for i in range(12) for a in "AE"]
    assert len({r["sha"] for r in rows}) == 24
    assert [r for r in rows if r["a"] == "A"] == [
        r for r in json.loads((BASE/"plan.json").read_bytes()) if r["a"] == "A"]
    assert plan["totals"] == {a: sum(r["n"] for r in rows if r["a"] == a)
                              for a in "AE"} == {"A": 289440, "E": 525348}
    assert [sum(plan["counts"][key].values()) for key in ("items", "facts", "decisions")] == [151, 138, 13]
    hits = json.loads((root/"anchors.json").read_bytes())
    assert len(hits) == 12 and all(len(row) == 3 for row in hits)
    assert sum(map(sum, hits)) == 26 and sum(map(all, hits)) == 5
