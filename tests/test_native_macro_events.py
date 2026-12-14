import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_processes import processes
from rtlprep.native_macro_events import recover, verify_macro
from rtlprep.native_spans import Refused
from scripts.check_rq_native_macro import verify


def test_explicit_and_default_macro_events(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""`define CLOCK clk
`define REG(q,d,c=`CLOCK) always_ff @(posedge (c)) q <= d;
module top(input logic a, clk, alt, output logic y,z);
  `REG(y,a)
  `REG(z,a,alt)
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    old = processes(design, tmp_path, native)
    result = recover(design, tmp_path, native, old)
    verify(result, old)
    assert result["totals"] == {"header": 2, "default": 1, "explicit": 1}
    rows = result["items"]["top"]
    assert [(r["signal"], r["origin"][1]) for r in rows if "signal" in r] == [("clk", 1), ("alt", 5)]
    rows[-1]["call"] = rows[0]["call"]
    with pytest.raises(AssertionError):
        verify(result, old)
    old["items"]["top"].pop()
    with pytest.raises(ValueError, match="population"):
        recover(design, tmp_path, native, old)


def test_wrong_edge():
    tokens = ["`REG", "`define", "REG", "posedge"]
    row = dict(macro="REG", call=0, definition=3, word="negedge")
    with pytest.raises(Refused, match="macro_token"):
        verify_macro(row, lambda i: (tokens, i))
