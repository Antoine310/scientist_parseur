"""Check both port directions and a deliberately excluded selection."""
from rtlprep.manifest import load_design
from rtlprep.native_bindings import bindings
from rtlprep.native_census import census
from rtlprep.native_chains import build as chains
from rtlprep.native_crossings import build
from rtlprep.native_hierarchy import project as hierarchy
from rtlprep.native_spans import project, assignment


def test_crossing(tmp_path):
    (tmp_path/"t.sv").write_text("""
module child(input logic a, sel, output logic y);
  assign y = a ^ sel;
endmodule
module t(input logic [1:0] x, output logic z);
  logic a, b;
  assign a = x[1];
  child u(.a(a), .sel(x[0]), .y(b));
  assign z = ~b;
endmodule
""")
    path = tmp_path/"design.json"
    path.write_text('{"top":"t","sources":["t.sv"]}')
    design = load_design(path)
    ref = census(design, tmp_path)
    ports = bindings(design, hierarchy(design), ref)
    writes = project(design, tmp_path, ref, ("assignment",), assignment, "native_write_spans_v1")
    branches = dict(ref, items={})
    graph = chains(design, tmp_path, ref, writes, branches)
    data = build(design, tmp_path, ref, ports, graph)
    assert data["totals"] == dict(paired=2, pairs=2, excluded=1)
    first, middle, last = data["items"]
    assert middle["reason"] == "expression_ElementSelect"
    assert first["source"][0] == last["sink"][0] == "t"
    assert first["sink"][0] == last["source"][0] == "t.u"
    assert first["readers"] == last["writers"]
    assert first["writers"] != last["readers"]
