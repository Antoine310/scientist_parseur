import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_spans import assignment, project


def run(tmp_path, text, families, describe):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text(text)
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    return project(design, tmp_path, native, families, describe, "fixture")["items"]["top"]


def test_write_spans(tmp_path):
    text = """module top(input logic a,b,clk, output logic y);
always_ff @(posedge clk) y <= a & b;
initial begin int i; i = 1; i += 1; end
endmodule
"""
    rows = run(tmp_path, text, ["assignment"], assignment)
    assert rows[0]["operator"] == "<=" and rows[0]["tokens"] == 5
    assert rows[0]["left"] == [[0, 2, 26]]*2 and rows[0]["right"] == [[0, 2, 31], [0, 2, 35]]
    assert rows[1]["operator"] == "=" and rows[2]["status"] == "compound"
    other = run(tmp_path, text.replace("a & b", "b & a"), ["assignment"], assignment)
    assert rows[0]["tokens_sha256"] != other[0]["tokens_sha256"]
