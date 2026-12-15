import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_positions import positions
from rtlprep.native_index_domain import domains
from scripts.check_rq_native_domains import verify


def test_dynamic_windows(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module top(input logic signed [2:0] i, input logic [-2:5] x, input logic [5:-2] y);
  wire [1:0] a = x[i+:2];
  wire [1:0] b = y[i-:2];
  wire c = y[i];
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    old = positions(design, tmp_path, native)
    result = domains(design, tmp_path, native, old)
    assert result["totals"] == {"conditional": 3}
    assert [(r["low"], r["high"], r["offset_at_low"], r["scale"]) for r in result["items"]] == [
        (-2, 3, 6, -1), (-1, 3, 0, 1), (-2, 3, 0, 1)]
    for row in result["items"]:
        verify(row)
    result["items"][0]["high"] += 1
    with pytest.raises(AssertionError):
        verify(result["items"][0])
    old["items"]["top"].clear()
    with pytest.raises(ValueError, match="missing index"):
        domains(design, tmp_path, native, old)


def test_refused_literal():
    row = dict(status="refused", kind="Element", left=0, right=0, value=1, reason="outside")
    verify(row)
    with pytest.raises(AssertionError):
        verify(dict(row, value=0))
