from rtlprep.manifest import load_design
from rtlprep.native_branches import branch, FAMILIES
from rtlprep.native_census import census
from rtlprep.native_chains import build as chains
from rtlprep.native_processes import processes
from rtlprep.native_precedence import build
from rtlprep.native_spans import project, assignment


def test_ordered_block(tmp_path):
    (tmp_path/"t.sv").write_text("""
module t(input logic en, output logic x);
  always_comb begin
    x = 1'b0;
    x = en;
    if (en) x = 1'b1; else x = 1'b0;
  end
endmodule
""")
    path = tmp_path/"design.json"
    path.write_text('{"top":"t","sources":["t.sv"]}')
    d = load_design(path)
    ref = census(d, tmp_path)
    w = project(d, tmp_path, ref, ("assignment",), assignment, "native_write_spans_v1")
    b = project(d, tmp_path, ref, FAMILIES, branch, "native_branch_spans_v1")
    result = build(d, tmp_path, ref, w, processes(d, tmp_path, ref),
                   chains(d, tmp_path, ref, w, b), dict(ref, items={}))
    assert result["totals"] == dict(blocking_order=1, opposite_arms=1, unknown=4)
