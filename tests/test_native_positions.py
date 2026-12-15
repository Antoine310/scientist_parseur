import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_positions import interval, positions
from scripts.check_rq_native_positions import verify


@pytest.mark.parametrize("args,reason", [
    ((0, 7, 1, "Simple", 3, 2, 2), "reversed"),
    ((3, 0, 1, "IndexedDown", 0, 2, 2), "outside"),
    ((3, 0, 8, "Element", 2, None, 1), "span"),
    ((3, 0, 1, "IndexedUp", 0, 0, 0), "unsupported_range"),
])
def test_refuse(args, reason):
    with pytest.raises(ValueError, match=reason):
        interval(*args)


def test_native_positions(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module top(input logic signed [7:0] s, input logic [0:7] u,
           input logic [3:0][1:0] p, input logic [2:0] i);
  wire signed [11:0] sx = s;
  wire [11:0] ux = u;
  wire [3:0] t = u;
  wire [2:0] a = u[2+:3];
  wire [2:0] b = s[4-:3];
  wire [1:0] c = p[2];
  wire d = u[i];
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    ref = census(design, tmp_path)
    got = positions(design, tmp_path, ref)
    verify(got, ref)
    rows = got["items"]["top"]
    assert [r["offset"] for r in rows if "offset" in r] == [3, 2, 4]
    assert [r["refusal"] for r in rows if "refusal" in r] == ["unresolved"]
    modes = [r["mode"] for r in rows if "mode" in r]
    assert modes == ["sign_extend", "zero_extend", "truncate_msb"]
    for raw in range(256):
        for mode, expected in zip(modes, [(raw if raw < 128 else raw-256) % 4096, raw, raw % 16]):
            bits = format(raw, "08b")
            actual = bits[-4:] if mode == "truncate_msb" else bits.rjust(12, bits[0] if mode == "sign_extend" else "0")
            assert int(actual, 2) == expected
    next(r for r in rows if "offset" in r)["offset"] += 1
    with pytest.raises(AssertionError):
        verify(got, ref)
    ref["total"] -= 1
    with pytest.raises(ValueError, match="changed native"):
        positions(design, tmp_path, ref)


def test_unknown_index_rejected_by_frontend(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("module top(input logic [0:7] u); wire e = u[3'bxxx]; endmodule\n")
    with pytest.raises(ValueError, match="strict elaboration"):
        census(Design(tmp_path / "design.json", "top", (src,), (), ()), tmp_path)
