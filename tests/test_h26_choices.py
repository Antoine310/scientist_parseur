from copy import deepcopy

import pytest

from rtlprep.guarded_priority import Guarded
from rtlprep.local_priority import equation, lane
from scripts.h20_check import isolated
from scripts.h26_choices import difference
from scripts.h26_proof import project


def compile_one(tmp_path, body, ports="input logic [3:0] a, input logic b,c, output logic y", *, cfg=""):
    pytest.importorskip("pyslang")
    code = f"module top({ports});\n{cfg}\nalways_comb begin\n{body}\nend\nendmodule\n"
    result = isolated(tmp_path, code, "top", "top.sv", compiler=Guarded)
    row, = result["items"]
    return row


@pytest.mark.parametrize("mode", [0, 1])
def test_permutation_with_bound_subtraction(tmp_path, mode):
    r = compile_one(tmp_path, "for(int unsigned i=0; i<W; i++) y[i] = M ? a[W-1-i] : a[i];",
                    "input logic [4:0] a, output logic [4:0] y",
                    cfg=f"localparam int unsigned W=5; localparam bit M={mode};")
    rule = r["rule"]
    assert [c["iterations"] for c in rule["choices"]] == [[j] for j in range(5)]
    for j in range(5):
        terms = lane(rule["targets"]["y"]["events"], j)
        assert equation(terms) == f"(1'd{mode} ? a[{4-j}] : a[{j}])"


def test_specialized_member_retains_disabled_assignment(tmp_path):
    cfg = "typedef struct packed {logic x; logic use_b;} c_t; localparam c_t CF=2'b10;"
    r = compile_one(tmp_path, "y = b ? a[0] : a[1];\nif (CF.use_b) y=c;", cfg=cfg)
    rule = r["rule"]
    assert rule["specialized"][0]["value"] is False
    assert len(rule["writes"]) == 2 and len(rule["targets"]["y"]["events"]) == 1
    assert sum("inactive" in r for r in rule["writes"].values()) == 1
    spec = dict(file="top.sv", first=3, last=6, inactive=[5], expected={"y": (1, "b", 4, None)},
                source="always_comb begin\ny = b ? a[0] : a[1];\nif (CF.use_b) y=c;\nend")
    assert project(rule, spec)["y"][1] == ["4"]
    with pytest.raises(ValueError):
        project(rule, dict(spec, inactive=[]))


def test_total_ladder_priority(tmp_path):
    rule = compile_one(tmp_path, "if (b) y=c ? a[0]:a[1]; else if(c) y=a[2]; else y=a[3];")["rule"]
    terms = lane(rule["targets"]["y"]["events"], 0)
    assert [t["when"] for t in terms] == ["!(b) && !(c)", "!(b) && (c)", ""]
    assert rule["fallback_tests"] == ["(b)"]
    assert [t["value"] for t in terms] == ["a[3]", "a[2]", "(c ? a[0] : a[1])"]


@pytest.mark.parametrize("body,why", [
    ("if (b) y=a[0];", "incomplete ladder"),
    ("if (b) y=a[0]; else begin y=c; y=b; end", "ladder fallback"),
    ("y = b ? a[0] : 1'bx;", "literal"),
    ("y = a ? b:c;", "conditional shape"),
    ("y = b ? a[0] : y;", "read of a local destination"),
    ("y = a[b];", "dynamic index domain"),
])
def test_unqualified_controls_stay_visible(tmp_path, body, why):
    row = compile_one(tmp_path, body)
    assert row["status"] == "refused" and row["reason"] == why and "rule" not in row


@pytest.mark.parametrize("expr,why", [("3-i", "index overflow"), ("i+1", "fixed index out of bounds")])
def test_loop_is_not_wrapping_arithmetic(tmp_path, expr, why):
    row = compile_one(tmp_path, f"for(int unsigned i=0;i<5;i++) y[i]=a[{expr}];",
                      "input logic [4:0] a,output logic [4:0] y")
    assert row["reason"] == why


@pytest.mark.parametrize("what", ["old", "missing", "extra", "writes", "inventory"])
def test_fixed_denominator(what):
    prior = dict(items=[dict(instance="t", slot=i, status="refused", inventory=["AlwaysComb"],
                             writes=1, reason="target") for i in [3, 5]])
    after = deepcopy(prior)
    selected, frozen = after["items"]
    selected["status"] = "compiled"
    assert len(difference(prior, after, {("t", 3)})) == 1
    if what == "old":
        frozen["reason"] = "wrong"
    elif what == "missing":
        after["items"].pop()
    elif what == "extra":
        after["items"].append(dict(frozen, slot=8))
    elif what == "writes":
        selected["writes"] += 1
    else:
        selected["inventory"] = ["AlwaysFF"]
    with pytest.raises(ValueError):
        difference(prior, after, {("t", 3)})


def test_warning_filter_is_exact_and_local():
    from scripts.h26_proof import check_warnings
    code = "one\nfoo[1]\nbar[1]"
    line = "%Warning-SELRANGE: sim.sv:2:7: Selection index out of range: 1:1 outside 0:0"
    assert check_warnings(line, code, [2]) == [2]
    for bad in ["", line+"\n"+line, line.replace("SELRANGE", "WIDTH"),
                line.replace("2:7", "3:7"), line.replace("1:1", "2:2")]:
        with pytest.raises(ValueError):
            check_warnings(bad, code, [2])
