from copy import deepcopy
import json

import pytest

from rtlprep.temporal_contracts import event_rule, overlay, sampled_guards
from scripts.lot4_check import equation
from scripts.lot4_oracles import forwarding
from scripts.lot4_temporal import render


def sample_pair():
    block = """
    always_comb begin
    for ( int unsigned i = 0 ; i < cfg . entries ; i ++ ) begin
      payload [ i ] = bus . rows [ i ] . result ;
      live [ i ] = bus . rows [ i ] . valid & ( ~ bus . rows [ i ] . ex . valid ) ;
    end
    for ( int unsigned i = 0 ; i < cfg . count ; i ++ ) begin
      if ( bus . updates [ i ] . valid && ! bus . updates [ i ] . ex_valid ) begin
        payload [ bus . updates [ i ] . trans_id ] = bus . updates [ i ] . data ;
        live [ bus . updates [ i ] . trans_id ] = 1 'b 1 ;
      end
    end end"""
    rows = []
    for line in block.splitlines():
        if line.strip().startswith(("payload", "live")):
            lhs, rhs = line.strip().split(" = ")
            rows.append(dict(slot=len(rows), status="physical", lhs=lhs.split(),
                             rhs=rhs.split()[:-1], operator="="))
    return (block.split(), rows, [("cfg.entries", 4), ("cfg.count", 3)],
            [(64, 16, 32), (4, 1, 32), (64, 16, 2), (4, 1, 2)])


def test_second_shape_and_render():
    rule = overlay(*sample_pair())
    assert (rule["targets"], rule["width"], rule["ports"]) == (["payload", "live"], 16, 3)
    assert rule["index"] == "bus.updates[i].trans_id"
    assert rule["guard"] == "bus.updates[i].valid&&!bus.updates[i].ex_valid"
    text = render(dict(overlay=dict(rule, instance="u", file="x.sv", span=[[1, 1, 1], [1, 9, 1]])))
    assert "#2/#3" in text and "0 à 2" in text and "bus.updates[i].data" in text


@pytest.mark.parametrize("change", ["order", "exception", "destination", "partial", "extra",
                                    "width", "bound", "index", "operand", "alias", "duplicate"])
def test_overlay_refuses_relaxed_patterns(change):
    tokens, rows, bounds, shapes = sample_pair()
    if change == "order":
        tokens[tokens.index("++")] = "--"
    elif change == "exception":
        tokens.remove("!")
    elif change == "destination":
        rows[3]["lhs"][2] = "other"
    elif change == "partial":
        rows[0]["operator"] = "<="
    elif change == "extra":
        tokens.insert(-1, "break")
    elif change == "width":
        shapes[2] = (32, 8, 2)
    elif change == "bound":
        bounds[0] = ("cfg.entries", 5)
    elif change == "index":
        shapes[-1] = (4, 1, 3)
    elif change == "operand":
        rows[3]["rhs"][-1] = "0"
    elif change == "alias":
        rows[1]["lhs"][0] = "payload"
    elif change == "duplicate":
        rows[2]["slot"] = 0
    with pytest.raises(ValueError):
        overlay(tokens, rows, bounds, shapes)


def test_reference_multiplexor_covers_all_five_ports_in_both_orders():
    for reverse, indices in ((False, range(4, -1, -1)), (True, range(5))):
        line, = [s for s in forwarding("", reverse).splitlines() if "expected =" in s]
        assert line.count("].data") == 5
        assert [line.index(f"wb[{j}].data") for j in indices] == sorted(
            line.index(f"wb[{j}].data") for j in range(5))


def nba():
    decision = dict(status="local_paths", target="d",
                    tests={"0": dict(predicate=["~", "rst_n"], at=[1, 2, 1]),
                           "1": dict(predicate=["en"], at=[1, 4, 1])},
                    writes={"4": dict(span=[[1, 3, 1], [1, 3, 5]], rhs=["'0"]),
                            "5": dict(span=[[1, 5, 1], [1, 5, 5]], rhs=["x"]),
                            "6": dict(span=[[1, 6, 1], [1, 6, 5]], rhs=["y"])},
                    paths=[dict(arms=[[0, "yes"]], ordered=[4], last=4),
                           dict(arms=[[0, "no"], [1, "yes"]], ordered=[5, 6], last=6),
                           dict(arms=[[0, "no"], [1, "no"]], ordered=[], last=None)])
    timing = dict(status="edge_nba_if_reached", procedure="AlwaysFF", owner=3,
                  span=[[1, 1, 1], [1, 8, 1]], events=[["posedge", "clk", 1], ["negedge", "rst_n", 2]])
    return decision, timing, {4: 8, 5: 8, 6: 8}


def test_order_before_edge_and_no_schedule():
    rule = event_rule(*nba())
    assert [r["last"] for r in rule["routes"]] == [4, 6, None]
    assert rule["routes"][1]["ordered"] == [5, 6]
    assert "(y)" in equation(rule) and "(x)" not in equation(rule)
    assert equation(json.loads(json.dumps(rule))) == equation(rule)


@pytest.mark.parametrize("change", ["overlap", "gap", "reset", "edge", "width", "order", "last", "clear"])
def test_nba_rejects_bad_routes(change):
    d, t, w = nba()
    if change == "overlap":
        d["paths"].append(d["paths"][1])
    elif change == "gap":
        d["paths"].pop()
    elif change == "reset":
        d["tests"]["0"]["predicate"] = ["rst_n"]
    elif change == "edge":
        t["events"][1][0] = "posedge"
    elif change == "width":
        w[4] = 4
    elif change == "order":
        d["paths"][1].update(ordered=[6, 5], last=5)
    elif change == "last":
        d["paths"][1]["last"] = 5
    elif change == "clear":
        d["writes"]["4"]["rhs"] = ["'1"]
    with pytest.raises(ValueError):
        event_rule(d, t, w)


def test_cross_process_read_requires_same_instance_and_events():
    sink = dict(event_rule(*nba()), instance="a")
    source = dict(deepcopy(sink), target="en", process=9)
    assert sampled_guards([source, sink]) == [dict(instance="a", reader=3, writer=9, before="en",
                                                  target="d", test=1, at=[1, 4, 1])]
    assert sampled_guards([dict(source, instance="b"), sink]) == []
    with pytest.raises(ValueError, match="different events"):
        sampled_guards([dict(source, clock="other"), sink])
    with pytest.raises(ValueError, match="multiple local writers"):
        sampled_guards([source, dict(source, process=10)])
