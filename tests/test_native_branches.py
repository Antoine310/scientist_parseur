import pytest

from rtlprep.manifest import Design
from rtlprep.native_branches import branch, FAMILIES
from rtlprep.native_census import census
from rtlprep.native_spans import project


def test_ordered_alternatives(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""module top(input logic [1:0] a, output logic y);
always_comb begin
  priority if (a[0]) y = a[1] ? 1 : 0;
  else begin
    unique case (a)
      0,1: y = 0;
      default: y = 1;
      2: y = 0;
    endcase
  end
end
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    rows = project(design, tmp_path, native, FAMILIES, branch, "fixture")["items"]["top"]
    assert [r["status"] for r in rows] == ["matched"]*3
    cond, ternary, cases = rows
    assert cond["qualifier"] == "priority" and cond["no"][0][1] == 4
    assert ternary["yes"][1] < ternary["no"][0]
    assert cases["qualifier"] == "unique" and cases["mode"] == "case"
    assert [len(r["labels"]) for r in cases["items"]] == [2, 0, 1]
    assert [r["action"][0][1] for r in cases["items"]] == [6, 7, 8]
    native["total"] -= 1
    with pytest.raises(ValueError, match="changed span census"):
        project(design, tmp_path, native, FAMILIES, branch, "fixture")
