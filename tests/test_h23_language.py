from copy import deepcopy
import json

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.syntax_map import build, lookup
from scripts.h23_intervals import intervals
from scripts.h23_language import events
from scripts.h23_linkcheck import rebind
from scripts.h23_syntax_oracle import reference

SOURCE = """`define BOTH(X,Y) ((X) && (Y))
package defs;
  typedef struct packed {logic ready; logic valid;} pair_t;
endpackage
module leaf(input logic clk, input defs::pair_t pair, output logic y);
  always_ff @(posedge clk) y <= `BOTH(pair.ready,pair.valid);
  assert property (@(posedge clk) pair.valid |=> y);
endmodule
module top #(parameter int N=2)(input logic clk, input defs::pair_t pair,
                                output logic [N-1:0] y);
  for(genvar j=0; j<N; ++j) begin: lanes
    leaf u(clk,pair,y[j]);
  end
  if (N==0) begin: absent
    logic ignored; always_latch if(clk) ignored <= pair.ready;
  end
endmodule
"""


def materialize(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path/"top.sv"
    src.write_text(SOURCE)
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    return design, build(design, tmp_path)


def test_named_and_other_links_macros_generate_and_inactive_branch(tmp_path):
    design, data = materialize(tmp_path)
    ref = census(design, tmp_path)
    oracle = reference(design, tmp_path, ref)
    ref.pop("source_fingerprint")
    assert ref == data["census"]
    assert oracle["traversal"] == digest(events(data["nodes"], data["tokens"]))
    assert intervals(design) == digest([row[2:] for row in data["nodes"]])
    rebind(design, tmp_path, data)
    assert data["origins"]["macro"] > 0
    assert {node[0] for node in data["nodes"]} >= {
        "PackageDeclaration", "AlwaysFFBlock", "AlwaysLatchBlock", "LoopGenerate"}
    processes = [lookup(data, o, i)["kind"] for o, group in ref["instances"].items()
                 for i, site in enumerate(group["sites"]) if site[0] == "process"]
    assert ref["families"]["process"] == len(processes) == 4
    assert processes.count("AlwaysFFBlock") == 2
    assert processes.count("ConcurrentAssertionMember") == 2
    assert "AlwaysLatchBlock" not in processes
    assert all("absent" not in name for name in data["links"])
    a, b = [f"top.lanes[{i}].u" for i in range(2)]
    assert data["links"][a] == data["links"][b]
    entry = next(i for i, site in enumerate(ref["instances"][a]["sites"]) if site[0] == "process")
    assert lookup(data, a, entry)["kind"] == "AlwaysFFBlock"
    idx = next(i for i, item in enumerate(data["outside"][a]) if item[0] == "ConcurrentAssertion")
    assert lookup(data, a, idx, outside=True)["status"] == "linked"
    assert lookup(data, "top", 0)["status"] == "no_syntax"
    assert any(lookup(data, "top", i)["status"] == "detached" for i in range(len(data["links"]["top"])))
    stored = json.loads(json.dumps(data))
    assert lookup(stored, b, entry) == lookup(data, b, entry)
    stored["links"][b][entry] = stored["links"][b][0]
    with pytest.raises(ValueError, match="moved"):
        rebind(design, tmp_path, stored)


def test_unknown_ordinals_and_corrupted_links(tmp_path):
    _, data = materialize(tmp_path)
    for o, s in (("x", 0), ("top", True), ("top", -1), ("top", 100000)):
        with pytest.raises(ValueError):
            lookup(data, o, s)
    for link in (-3, len(data["nodes"]), False):
        data["links"]["top"][0] = link
        with pytest.raises(ValueError, match="bad syntax link"):
            lookup(data, "top", 0)


def test_same_number_of_tokens_does_not_verify_intervals_or_parents():
    tokens = [["Identifier", "x", "file", [0, 0], None]]
    nodes = [["outer", None, 0, 1], ["inner", 0, 0, 1]]
    altered = deepcopy(nodes)
    altered[1][-1] = 0
    assert events(nodes, tokens) == events(altered, tokens)
    assert digest([r[2:] for r in nodes]) != digest([r[2:] for r in altered])
    altered[1][1] = 1
    with pytest.raises(ValueError, match="syntax parent"):
        events(altered, tokens)


def test_receipt_is_not_a_source_link_and_mutation_is_detected():
    from rtlprep.syntax_map import SCHEMA
    from rtlprep.syntax_evidence import supplement
    from scripts.h23_linkcheck import verify_supplement

    ids = dict(configuration_id="c", population_sha256="p")
    ref = dict(**ids, instances={"u": {"sites": [["conversion", "body", None]]}})
    data = dict(**ids, schema=SCHEMA, links={"u": [-2]}, census=ref, nodes=[])
    views = {name: dict(**ids, items=[]) for name in (
        "ports", "identifiers", "adapters", "written", "delivery", "domains", "slices", "residual")}
    views.update(census=ref, constructs=dict(**ids, links={}),
                 positions=dict(**ids, items={"u": [{"slot": 0, "refusal": "non_integral"}]}))
    gaps = dict(profiles=[{"view": "positions"}], rows={"u": [["conversion", "body", None, "", "", "", [0]]]})
    data["supplement"] = deepcopy(supplement(data, views))
    verify_supplement(data, gaps, views)
    answer = lookup(data, "u", 0)
    assert answer["status"] == "no_syntax" and "tokens" not in answer
    assert answer["receipts"]["positions"]["refusal"] == "non_integral"
    del data["supplement"]["u"]["0"]["positions"]["refusal"]
    with pytest.raises(ValueError, match="alternate fields changed"):
        verify_supplement(data, gaps, views)


def test_synthetic_operator_preserves_compound_parent_and_root(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("module top(input logic a,b, output logic y); always_comb begin y=a; y |= b; end endmodule")
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    data = build(design, tmp_path)
    root = lookup(data, "top", 0)
    assert root["status"] == "no_syntax" and root["implicit"]["identity"] == ["instance", "top", "top"]
    site, = [i for i, row in enumerate(data["census"]["instances"]["top"]["sites"])
             if row[0] == "binary_operator"]
    generated = lookup(data, "top", site)
    assert generated["status"] == "no_syntax" and "tokens" not in generated
    assert generated["implicit"]["identity"] == ["binary_operator", "BinaryOr"]
    parent = lookup(data, "top", generated["implicit"]["compound_assignment"])
    assert [t[1] for t in parent["tokens"]] == ["y", "|=", "b"]


def test_names_not_present_in_syntax_are_not_promoted():
    from rtlprep.syntax_map import SCHEMA
    sample = dict(schema=SCHEMA, configuration_id="c", population_sha256="p",
                  outside={"u": [["NamedValue", "actual", -2], ["EmptyArgument", "body", -2]]},
                  nodes=[], names={"u": {"0": ["name", "Variable", "a", "u.a"]}})
    assert lookup(sample, "u", 0, outside=True)["resolved"] == ["name", "Variable", "a", "u.a"]
    assert lookup(sample, "u", 1, outside=True)["resolved"] is None


def test_swapped_implicit_parents_do_not_pass_by_count(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("module top(input logic a,b, output logic y); always_comb begin y=a; y |= a; y |= b; end endmodule")
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    data = build(design, tmp_path)
    rebind(design, tmp_path, data)
    left, right = [row for row in data["implicit"]["top"].values() if "compound_assignment" in row]
    left["compound_assignment"], right["compound_assignment"] = right["compound_assignment"], left["compound_assignment"]
    with pytest.raises(ValueError, match="wrong compound parent"):
        rebind(design, tmp_path, data)
