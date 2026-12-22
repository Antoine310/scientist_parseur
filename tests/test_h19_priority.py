import pytest

from rtlprep.local_priority import compile_rules, equation, explain, lane
from scripts.h19_miters import DOWN
from test_h19_paths import fixture


def event(slot, index, tests, value):
    return dict(slot=slot, iteration=None, index=index, tests=tests, value=value)


def test_matching_lane_must_hit_after_its_own_default():
    events = [event(5, 0, [], "a"), event(6, 1, [], "b"),
              event(7, "addr", ["req", "!cancel"], "payload"), event(8, 1, ["flush"], "zero")]
    t = lane(events, 0)
    assert [r["slot"] for r in t] == [7, 5]
    assert equation(t) == "(req && !cancel && (addr == 0) ? payload : a)"
    assert equation(lane(events, 1)) == "(flush ? zero : (req && !cancel && (addr == 1) ? payload : b))"
    assert events[2]["tests"] == ["req", "!cancel"]
    with pytest.raises(ValueError, match="default"):
        lane(events[1:], 0)
    with pytest.raises(ValueError, match="default"):
        equation(t[:1])


def compile_one(tmp_path, text):
    args = fixture(tmp_path, text)
    processes = {(o, s) for o, group in args[2]["instances"].items()
                 for s, site in enumerate(group["sites"]) if site[0] == "process"}
    rule, = compile_rules(*args, processes)
    return rule


def test_reversal_changes_the_winner_and_keeps_source_links(tmp_path):
    text = DOWN.replace("module down", "module top")
    for fragment, order in [("j=2; j>=0; j--", [0, 1, 2]), ("j=0; j<3; j++", [2, 1, 0])]:
        rule = compile_one(tmp_path, text.replace("j=2; j>=0; j--", fragment))
        events = rule["targets"]["pick"]["events"]
        winners = lane(events, 0)
        assert [r["iteration"] for r in winners] == order + [None]
        assert [r["value"] for r in winners] == [f"bus[{i}]" for i in order]+["idle"]
        assert [r["when"] for r in winners] == [f"(en[{i}])" for i in order]+[""]
        assert len(rule["writes"]) == 2
        assert "L5:" in explain(rule, "pick", 0)
        with pytest.raises(ValueError, match="cell"):
            explain(rule, "pick", 1)


def test_statement_order_within_iteration_and_negative_arm(tmp_path):
    rule = compile_one(tmp_path, """module top(input logic [1:0] a,b, input logic inhibit,
    output logic y);
    always_comb begin
      y=1'b0;
      for(int j=0; j<2; j++) begin
        if(a[j]) y=1'b1;
        if(!b[j]) y=1'b0; else if(inhibit) y=1'b1;
      end
    end
    endmodule""")
    events = rule["targets"]["y"]["events"]
    assert [e["iteration"] for e in events] == [None, 0, 0, 0, 1, 1, 1]
    assert events[-1]["tests"] == ["!((!b[1]))", "(inhibit)"]
    assert [t["slot"] for t in lane(events, 0)] == [e["slot"] for e in reversed(events)]


@pytest.mark.parametrize("body", [
    "if (a) y=b;",  # incomplete cover
    "y=a; if (b) y=~y;",  # reads a destination
    "y=a; if (b) y=1'bx;",
    "y=a; y=two;",  # narrowing
    "y=a; case (b) 0:y=b; default:y=a; endcase",
    "y=a; for (int j=0;j<3;j++) y=two[j];",  # out of range
    "y=a; for (int j=0;j<2;j++) if (b) break;",
    "y=a; for (int j=0;j<2;j++) for(int k=0;k<2;k++) y=two[k];",
    "y=a; if (b) y=fun(a);",
    "y=a; for (int unsigned j=1;j>=0;j--) y=two[j];",
])
def test_refuse_incomplete_or_unsupported_process(tmp_path, body):
    src = """module top(input logic a,b, input logic [1:0] two, output logic y);
      function automatic logic fun(input logic x); return ~x; endfunction
      always_comb begin """ + body + " end endmodule"
    args = fixture(tmp_path, src)
    slot, = [s for s, site in enumerate(args[2]["instances"]["top"]["sites"]) if site[0] == "process"]
    with pytest.raises(ValueError):
        compile_rules(*args, {("top", slot)})


def test_no_cross_process_precedence_or_nba(tmp_path):
    args = fixture(tmp_path, """module top(input logic a, clk, output logic y);
    always_ff @(posedge clk) y<=a;
    endmodule""")
    slot, = [s for s, site in enumerate(args[2]["instances"]["top"]["sites"]) if site[0] == "process"]
    with pytest.raises(ValueError, match="combinational"):
        compile_rules(*args, {("top", slot)})
    with pytest.raises(ValueError, match="unknown process"):
        compile_rules(*args, {("foreign", slot)})


def test_replay_only_single_binary_input(tmp_path):
    from scripts.h19_check import counterexample
    path = tmp_path/"fixture.vcd"
    text = r"$var wire 3 v0 \bits $end" + "\n#-1\nb011 v0\n#0\n"
    path.write_text(text)
    assert counterexample(path, 3) == "011"
    for altered in [text.replace("011", "01x"), text.replace("011", "11"),
                    text+"b111 v0\n", text.replace("bits", "other")]:
        path.write_text(altered)
        with pytest.raises(ValueError):
            counterexample(path, 3)


def test_reject_function_bound_even_when_constant(tmp_path):
    text = """module top(input logic a, output logic y);
      function automatic int limit(); return 2; endfunction
      always_comb begin
        y=1'b0;
        for(int p=0; p<limit(); p++) y=a;
      end
    endmodule"""
    with pytest.raises(ValueError, match="bound expression|unqualified loop"):
        compile_one(tmp_path, text)
