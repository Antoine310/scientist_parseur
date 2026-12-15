import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_packages import packages
from scripts.check_rq_native_packages import verify


def test_reachable_package_declarations(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
package p;
  parameter int WIDTH = 4;
  parameter int UNUSED = 7;
endpackage
package q;
  parameter int WIDTH = p::WIDTH + 1;
  function automatic int f(input int arg);
    return WIDTH + arg;
  endfunction
endpackage
module top(input int a, output wire [31:0] b);
  localparam int WIDTH = 1;
  assign b = q::f(a) + WIDTH;
  if (0) begin : off
    wire [31:0] y = p::UNUSED;
  end
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    result = packages(design, tmp_path, native)
    assert verify(result, native) == (1, 2)
    assert {r["target"] for r in result["uses"]} == {"q::f"}
    assert {(r["owner"], r["target"]) for r in result["edges"]} == {
        ("q::f", "q::WIDTH"), ("q::WIDTH", "p::WIDTH")}
    assert result["declarations"]["p::WIDTH"]["source"] == [0, 3, 17]
    result["edges"].pop()
    with pytest.raises(AssertionError):
        verify(result, native)
    native["total"] += 1
    with pytest.raises(ValueError, match="unmatched package census"):
        packages(design, tmp_path, native)
