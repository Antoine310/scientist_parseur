import pytest

from rtlprep.scope_sites import enclosing, named_blocks


def test_syntactic_scopes():
    pytest.importorskip("pyslang")
    report = named_blocks('begin : a\n // end\n begin : b\n "end"\n end\nend')
    assert [b["name"] for b in enclosing(report, 4, 4)] == ["a", "b"]
    assert enclosing(report, 3, 4) is None
    for raw in ("begin : a", "end"):
        assert enclosing(named_blocks(raw), 1, 1) is None


def test_parameters():
    pytest.importorskip("pyslang")
    from rtlprep.scope_values import elaborate

    source = b"module top #(parameter int Q=-2); endmodule"
    row = elaborate({"s.sv": source}, "top")["instances"]["top"]
    assert row["parameters"]["Q"]["value"] == -2
    assert row["parameters"]["Q"]["signed"]
    with pytest.raises(ValueError):
        elaborate({"s.sv": source.replace(b"int Q=-2", b"logic Q=1'bx")}, "top")


def test_array_profile():
    pytest.importorskip("pyslang")
    from scripts.check_scope_array import source, check, elaborate

    doc = check(elaborate({"grid.sv": source(1)}, "grid"), 1)
    with pytest.raises(ValueError):
        check(doc, 0)
    doc["instances"]["grid.left_bank.g[1].even_match.u"]["parameters"]["ID"]["value"] = 10
    with pytest.raises(ValueError):
        check(doc, 1)


def test_ambiguous():
    pytest.importorskip("pyslang")
    from scripts.check_scope_array import source, elaborate
    from rtlprep.scope_values import resolve

    doc = elaborate({"grid.sv": source(1)}, "grid")
    site = doc["snapshot"], "grid.sv", 6
    assert len(resolve(doc, *site)["candidates"]) == 4
    assert resolve(doc, *site, path="grid.left_bank.g[0].even_match.u")["status"] == "unresolved"
    with pytest.raises(ValueError):
        resolve(doc, "other", "grid.sv", 6)
    doc["instances"].pop("grid")
    with pytest.raises(ValueError):
        resolve(doc, *site)


def test_scope_skip():
    pytest.importorskip("pyslang")
    from scripts.scope_route import scoped

    files = {"m": "if (FLAG) begin : g\n m u(\n .p(next),\n .q(y));\nend"}
    assert scoped(files, ["top.g.u", "p", 1])[2] == "depth_reached"
    assert scoped(files, ["top.bad.u", "p", 1])[2] == "scope_mismatch"
    assert scoped(dict(files, n=files["m"]), ["top.g.u", "p", 1])[2] == "ambiguous"


def test_decision_provenance():
    pytest.importorskip("pyslang")
    from scripts.q7_transfer import snapshot
    from rtlprep.guard_table import extract

    data = snapshot("relay", single_edge=True)
    rec = extract(data, "relay.a", "y")
    assert len(rec["decision"]["writes"]) == 2
    data["facts"]["relay.a"]["14"]["timing"] = {}
    with pytest.raises((KeyError, ValueError)):
        extract(data, "relay.a", "y")


@pytest.mark.parametrize("mutation", ["overlap", "gap", "priority"])
def test_partition(mutation):
    from rtlprep.guard_table import truth_table

    paths = [dict(arms=[[0, "yes"]], ordered=[1, 2], last=2),
             dict(arms=[[0, "no"]], ordered=[], last=None)]
    record = dict(decision=dict(paths=paths, tests={"0": dict(predicate=["a"])},
                                writes={"1": {}, "2": {}}))
    assert truth_table(record)["rows"]["1"]["masked"] == [1]
    if mutation == "overlap":
        paths.append(paths[0])
    elif mutation == "gap":
        paths.pop()
    else:
        paths[0]["last"] = 1
    with pytest.raises(ValueError):
        truth_table(record)


def test_old_capture(tmp_path):
    pytest.importorskip("pyslang")
    import json
    from scripts.relay_map import run
    from scripts.relay_order import check
    from scripts.relay_step import model

    data = run()
    (tmp_path/"relay-map.json").write_text(json.dumps(data))
    (tmp_path/"relay-order.json").write_text(json.dumps(check(data)))
    step = model(tmp_path)
    assert step(6, 3, 5, 13) == (0, 1, 7)
    assert step(6, 3, 5, 7) == (5, 10, 9)
    with pytest.raises(ValueError):
        step(1, None, 2, 0)
    data["ports"]["relay.c.x"] = "relay.u"
    (tmp_path/"relay-map.json").write_text(json.dumps(data))
    with pytest.raises(ValueError):
        model(tmp_path)


def test_trace_rejections():
    from scripts.relay_sim import check
    from scripts.relay_step import reference

    for raw, error in [("OBS 1 0 1 0", "sequence"), ("OBS 0 0 1 1", "mismatch"),
                       ("OBS 0 0 1 0", "incomplete")]:
        with pytest.raises(ValueError, match=error):
            check([raw], reference)


def test_interventions_fix_other_bits():
    from rtlprep.paired_effects import paired_effects

    table = [(i & 1, (i >> 2) & 1) for i in range(8)]
    result = paired_effects(table, ["x", "y"])
    assert result["x"] == dict(pairs=4, changed=[4, 0], first=[[0, 1], None])
    assert result["y"]["changed"] == [0, 0]
    with pytest.raises(ValueError):
        paired_effects(table[:-1], ["x"])
    with pytest.raises(ValueError):
        paired_effects(table, ["x", "x"])
