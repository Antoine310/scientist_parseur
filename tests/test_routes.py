import pytest

from rtlprep.port_query import restrict
from scripts.port_factor import sample


def test_exact_refusal():
    doc = sample(2, True)
    row = doc["records"][1]
    row.update(signal=None, refusal="expression")
    assert restrict(doc, [["top.u", "p001"]])["records"] == [row]


@pytest.mark.parametrize("targets", [[], [["u", "p000"]], [["top.u", "p001"]]*2,
                                     [["top.u", "p"]], ["ab"]])
def test_bad_query(targets):
    with pytest.raises(ValueError):
        restrict(sample(2, True), targets)


def test_named():
    pytest.importorskip("pyslang")
    from scripts.named_rtl import select_ports

    files = {"m": "mod #(.p(1)) u(\n .ignored(.p(1)),\n .p(f(1,\n 2)),\n .q\n);"}
    excerpt, hits = select_ports(files, [["top.u", "p"]])
    assert hits == [["u", "p", "m", 3, 4]]
    assert len(excerpt["m"]) == 3
    assert select_ports(files, [["top.u", "q"]])[1][0][-2:] == [5, 5]
    assert select_ports(files, [["top.u", "z"]]) == ({}, [])


def test_symbol_chain():
    from rtlprep.port_query import ascend

    def edge(path, parent, signal):
        return dict(instance=path, port="p", parent=parent, signal=parent+"."+signal,
                    producer_symbol=[parent, 3], consumer_symbol=[path, 3],
                    direction="In", flow="parent_to_child")

    a, b = edge("t.gen.u.v", "t.gen.u", "p"), edge("t.gen.u", "t", "z")
    for rows, reason in [([a, b], "depth_reached"), ([a], "unresolved"),
                         ([a, b, b], "ambiguous"), ([a, dict(b, refusal="cast")], "cast"),
                         ([a, dict(b, consumer_symbol=["t.gen.u", 4])], "symbol_mismatch")]:
        result = ascend(rows, a["instance"], "p", 2)
        assert result["stop"] == reason
        assert len(result["steps"]) == (2 if reason == "depth_reached" else 1)


def test_no_cross_parent_capture():
    from rtlprep.port_query import ascend

    decoy = dict(instance="a.child", port="p", refusal="wrong")
    assert ascend([decoy], "b.child", "p", 1) == dict(steps=[], stop="unresolved")
    with pytest.raises(ValueError):
        ascend([], "b.child", "p", True)


def test_syntax_follow():
    pytest.importorskip("pyslang")
    from scripts.route_cost import follow

    files = {"a": "x u(\n .p(next),\n .q(y));", "b": "y v(\n .next,\n .z(x));"}
    query = ["top.v.u", "p", 2]
    assert follow(files, query)[1:] == ([["u", "p", "a", 2], ["v", "next", "b", 2]],
                                       "depth_reached")
    assert follow(dict(files, c=files["b"]), query)[2] == "ambiguous"
    assert follow(dict(files, a=files["a"].replace("next", "a+b")), query)[2] == "unsupported"
    assert follow(files, ["top.v.g.u", "p", 2])[2] == "unresolved"


def test_route_grading():
    import json
    from scripts.route_answers import ANSWERS
    from scripts.route_pilot import grade

    for key, answers in ANSWERS.items():
        assert grade(key, json.dumps(answers))["exact"]
        assert not grade(key, json.dumps(answers[::-1]))["exact"]
        assert not grade(key, json.dumps(answers[:-1]))["exact"]
        assert grade(key, json.dumps([None]*len(answers)))["steps"] == ["abstained"]*len(answers)
        changed = [[a, f, n+1] for a, f, n in answers]
        assert set(grade(key, json.dumps(changed))["steps"]) == {"wrong_citation"}
