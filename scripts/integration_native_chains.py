"""Pinned Slang integration, including repeated physical coordinates."""
from rtlprep.manifest import load_design
from rtlprep.native_branches import branch, FAMILIES
from rtlprep.native_census import census
from rtlprep.native_chains import build
from rtlprep.native_spans import project, assignment


def test_repeated_scope(tmp_path):
    (tmp_path/"t.sv").write_text("""
module t(input logic en, x);
  for (genvar i=0; i<2; ++i) begin : lane
    logic a,b,c;
    always_comb begin
      if (en) a = x; else a = ~x;
      b = a;
      c = b;
    end
  end
endmodule
""")
    path = tmp_path/"design.json"
    path.write_text('{"top":"t","sources":["t.sv"]}')
    design = load_design(path)
    ref = census(design, tmp_path)
    writes = project(design, tmp_path, ref, ("assignment",), assignment, "native_write_spans_v1")
    branches = project(design, tmp_path, ref, FAMILIES, branch, "native_branch_spans_v1")
    result = build(design, tmp_path, ref, writes, branches)["items"]["t"]
    a, b, c, d, e, f, g, h = [k for k, _ in result["targets"]]
    assert result["edges"] == [[a, c], [b, c], [c, d], [e, g], [f, g], [g, h]]
    assert result["paths"] == 4
    assert not result["guards"]
    assert [s for s, _, _ in result["disagreements"]] == [a, b, e, f]
    assert [actual[0][1] for _, _, actual in result["disagreements"]] == ["yes", "no"] * 2

    from rtlprep.native_processes import processes
    from rtlprep.native_scopes import build as scoped
    import json
    args = (design, tmp_path, ref, writes, branches, processes(design, tmp_path, ref))
    chains = build(design, tmp_path, ref, writes, branches)
    receipts = scoped(*args, chains)["items"]["t"]
    replay = scoped(*args, json.loads(json.dumps(chains)))["items"]["t"]
    assert json.dumps(receipts) == json.dumps(replay)
    assert [r["slot"] for r in receipts] == [a, b, e, f]
    assert [r["links"][0][1] for r in receipts] == ["yes", "no"] * 2
    first, second, third, fourth = [r["process"] for r in receipts]
    assert first == second != third == fourth
