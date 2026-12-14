import pytest

from rtlprep.manifest import Design
from rtlprep.native_bindings import bindings
from rtlprep.native_census import census
from rtlprep.native_hierarchy import project
from rtlprep.native_port_residual import residual
from rtlprep.native_slices import slices
from scripts.check_rq_native_residual import verify

RTL = """
module child(input logic [0:1][1:0] x, input logic [3:0] y, output wire [0:1][1:0] z);
  assign z = x ^ y;
endmodule
module top(input logic [7:0] a, output wire [3:0] b);
  child c(a[5:2], '1, b);
  child d(a[3:0], 'x, );
endmodule
"""


def test_port_equivalence(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text(RTL)
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native, hierarchy = census(design, tmp_path), project(design)
    old = bindings(design, hierarchy, native)
    prior = slices(design, hierarchy, native, old)
    result = residual(design, hierarchy, native, old, prior)
    verify(result, hierarchy, old, prior)
    a, fill, b, _, unknown, empty = result["items"]
    assert (a["signal"], a["offset"], a["width"]) == ("top.a", 2, 4)
    assert (b["signal"], b["offset"], b["width"]) == ("top.b", 0, 4)
    assert fill["bit"] == 1 and fill["width"] == 4
    assert unknown["reason"] == "unknown_fill"
    assert empty["status"] == "output_without_expression"
    a["offset"] += 1
    with pytest.raises(AssertionError):
        verify(result, hierarchy, old, prior)
    prior["items"].pop()
    with pytest.raises(ValueError, match="changed slice"):
        residual(design, hierarchy, native, old, prior)
