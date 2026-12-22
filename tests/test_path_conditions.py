from copy import deepcopy
from types import SimpleNamespace

import pytest

from rtlprep.path_conditions import annotate, local_decision, opposite


def site(slot, arm):
    return dict(instance="t", slot=slot, span=[[0, slot, 1], [0, slot, 4]],
                guard_status="if_view_only", timing=dict(owner=5, status="always_comb"),
                guards=[dict(slot=6, arm=arm, span=[[0, 3, 1], [0, 3, 2]])])


def test_common_evaluation_only():
    left, right = site(7, "yes"), site(8, "no")
    assert opposite(left, right) == [6]
    assert opposite(left, left) == []
    assert opposite(left, dict(right, instance="u")) == []
    assert opposite(left, dict(right, guard_status="unresolved")) == []
    assert opposite(left, dict(right, timing={"owner": 9})) == []
    assert opposite(dict(left, timing={}), dict(right, timing={})) == []
    right["guards"][0]["slot"] = 20
    assert opposite(left, right) == []
    right["guards"][0].update(slot=6, span=[])
    with pytest.raises(ValueError, match="coordinate drift"):
        opposite(left, right)


def test_same_path_vs_alternatives_and_deferred_write():
    x, y, z = (("t", k) for k in (7, 8, 9))
    facts = {"7": site(7, "yes"), "8": site(8, "no"), "9": site(9, "no")}
    facts["7"]["timing"]["status"] = "edge_nba_if_reached"
    refusal = dict(status="refused", reason="partial_target")
    data = dict(facts={"t": facts}, decisions={"t": {"7": refusal}})
    graph = SimpleNamespace(view=SimpleNamespace(data=data),
                            forward={1: [(2, x), (2, y), (4, z)], 2: [(3, None)], 3: [(4, z)]})
    result = annotate(graph, [1, 2, 3, 4], [x, None, z])
    assert result["feasible"] == "unknown"
    assert result["conditional_nba_steps"] == [0]
    assert result["opposite_on_path"] == [dict(steps=[0, 2], opposite_if=[6])]
    a, b, c = result["steps"]
    assert a["decision"] == refusal and "decision" not in c
    assert a["alternatives"] == [dict(site=list(y), span=facts["8"]["span"], opposite_if=[6])]
    assert b == dict(kind="shared_symbol")


def test_reached_can_be_overwritten():
    rule = dict(status="local_paths", writes={"7": {}, "8": {}}, paths=[
        dict(ordered=[7, 8], last=8), dict(ordered=[], last=None), dict(ordered=[7], last=7)])
    assert local_decision(rule, 7) == dict(status="local_paths", reached=[0, 2], last=[2])
    wrong = deepcopy(rule)
    wrong["paths"][0]["last"] = 7
    with pytest.raises(ValueError, match="last write drift"):
        local_decision(wrong, 7)
    with pytest.raises(ValueError, match="decision identity"):
        local_decision(rule, 99)
