import pytest

from rtlprep.array_dependencies import Unsupported
from rtlprep.controller_nba import read_event, reset_input
from scripts.oracle_controller_nba_pr197 import EDGES, EVENT_ORDER, HOLDS
from scripts.run_controller_nba_pr197 import verify_observations


def test_event_rejects_qualification_and_level_sensitivity():
    expr = {"kind": "NamedValue", "type": "logic"}
    event = {"kind": "SignalEvent", "edge": "PosEdge", "expr": expr}
    resolve = lambda node: "m.clk" if node is expr else None
    assert read_event(event, "/edge", resolve)["signal"] == "m.clk"
    with pytest.raises(Unsupported, match="requires_unqualified_edge"):
        read_event({**event, "iffCond": expr}, "/edge", resolve)
    with pytest.raises(Unsupported, match="requires_unqualified_edge"):
        read_event({**event, "edge": "None"}, "/edge", resolve)


def test_reset_rejects_active_high_and_signed_width_change():
    signal = {"kind": "NamedValue", "type": "logic"}
    zero = {"kind": "IntegerLiteral", "type": "bit[0:0]", "constant": "1'b0", "value": "1'b0"}
    literal = {"kind": "Conversion", "type": "logic", "constant": "1'b0", "operand": zero}
    predicate = {"kind": "BinaryOp", "op": "Equality", "type": "logic", "left": signal, "right": literal}
    assert reset_input(predicate, lambda _: "m.rst_n") == "m.rst_n"
    one = {**zero, "constant": "1'b1", "value": "1'b1"}
    for changed in ({**literal, "constant": "1'b1", "operand": one},
                    {**literal, "type": "logic signed[1:0]"}):
        with pytest.raises(Unsupported, match="requires_active_low_reset"):
            reset_input({**predicate, "right": changed}, lambda _: "m.rst_n")


def test_observation_oracle_requires_every_event_and_timing_boundary():
    edges = [f"FSM_EDGE {' '.join(map(str, row))}" for row in EDGES]
    holds = [f"FSM_HOLD {' '.join(map(str, row))}" for row in HOLDS]
    def trace():
        by_kind = {"EDGE": iter(edges), "HOLD": iter(holds)}
        return [next(by_kind[kind]) for kind in EVENT_ORDER]

    original = trace()
    assert verify_observations("\n".join(original))["clock_edges"] == 8
    with pytest.raises(AssertionError):
        verify_observations("\n".join(original[:-3] + original[-2:]))
    with pytest.raises(AssertionError):
        verify_observations("\n".join(edges + holds))
    holds[2] = "FSM_HOLD 0 0 5 5"
    with pytest.raises(AssertionError):
        verify_observations("\n".join(trace()))
