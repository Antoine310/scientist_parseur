import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_operators import operators
from rtlprep.operator_oracle import expected


def test_operator_spellings(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module top(input logic signed [3:0] a,b);
  wire [3:0] x = ((a + b) >>> 1) ^~ -a;
  wire y = (a & b) && (~^a);
  initial begin
    int i;
    ++i;
    i--;
  end
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    result = operators(design, tmp_path, native)
    assert result["totals"] == {"matched": 9}
    assert {r["token"]: r["operation"] for r in result["items"]["top"]} == {
        "+": "Add", ">>>": "ArithmeticShiftRight", "^~": "BinaryXnor", "-": "Minus",
        "&": "BinaryAnd", "&&": "LogicalAnd", "~^": "BitwiseXnor",
        "++": "Preincrement", "--": "Postdecrement"}
    native["total"] += 1
    with pytest.raises(ValueError, match="changed operator census"):
        operators(design, tmp_path, native)


def test_refuse_ambiguous_increment():
    assert expected("unary_operator", "++", [1, 2, 1], [2, 2, 2]) is None
    assert expected("binary_operator", "!", None, None) is None
