from copy import deepcopy

import pytest

from rtlprep.extended_priority import Extended
from rtlprep.local_priority import equation, lane
from rtlprep.process_coverage import measure
from scripts.h20_extended import delta
from scripts.h20_oracles import GRID, TABLES
from scripts.h20_reference import reference
from test_h19_paths import fixture


def run(tmp_path, text):
    args = fixture(tmp_path, text)
    inventory = reference(*args[:3], args[-1])
    doc = measure(*args, inventory, compiler=Extended)
    row, = doc["items"]
    return row


def test_manual_tables_and_delta():
    assert len(TABLES) == 14
    assert sum(len(row[-1]) for row in TABLES.values()) == 50
    a = dict(instance="a", slot=1, status="refused", inventory=["x"])
    b = dict(instance="b", slot=2, status="compiled", inventory=["x"])
    old = dict(items=[a, b])
    new = deepcopy(old)
    new["items"][0]["status"] = "compiled"
    assert delta(old, new) == [["a", 1]]
    new["items"][1]["status"] = "refused"
    with pytest.raises(ValueError, match="earlier"):
        delta(old, new)
    with pytest.raises(ValueError, match="denominator"):
        delta(old, dict(items=[b]))


def test_case_default_midway_and_grouped_labels(tmp_path):
    row = run(tmp_path, """module top(input logic a,b, input logic [1:0] s, output logic y);
    always_comb case(s)
      2'd2,2'd0: y=a;
      default: y=b;
      2'd3: y=~a;
    endcase endmodule""")
    rule = row["rule"]
    assert {r["arm"]:r["codes"] for r in rule["partition"]["arms"]} == {
        "item0": [2, 0], "item1": [3], "default": [1]}
    assert [r["value"] for r in lane(rule["targets"]["y"]["events"], 0)] == ["a", "(~a)", "b"]


@pytest.mark.parametrize("text", [
    "case (s) 2'd1:y=a; endcase",
    "case (s) 2'd0:y=a; 2'd0:y=b; default:y=a; endcase",
    "casez (s) 2'b1?:y=a; default:y=b; endcase",
    "case (s) 2'd0:y=y; default:y=b; endcase",
    "case (s) 2'd0:z=a; default:y=b; endcase",
    "begin y=z; z=a; end",
    "begin if (b) z=a; y=z; end",
    "begin z=a; for(int i=0;i<2;i++) for(int j=0;j<2;j++) for(int k=0;k<2;k++) y=z; end",
])
def test_unqualified_controls_refused(tmp_path, text):
    row = run(tmp_path, "module top(input logic a,b,input logic [1:0] s,output logic y,z); "
              "always_comb "+text+" endmodule")
    assert row["status"] == "refused" and "rule" not in row


def test_nested_dynamic_order_and_read_time(tmp_path):
    rule = run(tmp_path, GRID.replace("module grid", "module top"))["rule"]
    events = rule["targets"]["tmp"]["events"]
    assert [(e["outer_iteration"], e["iteration"]) for e in events[1:]] == [
        (0, 2), (0, 1), (0, 0), (1, 2), (1, 1), (1, 0)]
    assert rule["reads_after_writes"][0]["after"] == 7
    assert equation(lane(events, 0)) in rule["targets"]["y"]["events"][0]["value"]


def test_read_is_not_rewritten_by_a_later_assignment(tmp_path):
    row = run(tmp_path, """module top(input logic a,b,output logic y,z);
    always_comb begin z=a; y=z; z=b; end endmodule""")
    assert row["rule"]["targets"]["y"]["events"][0]["value"] == "(a)"


def test_multi_bit_temporary_remains_unqualified(tmp_path):
    row = run(tmp_path, """module top(input logic [1:0] a,output logic [1:0] y,z);
    always_comb begin z=a; y=z; end endmodule""")
    assert row["status"] == "refused" and row["reason"] == "partial temporary"
