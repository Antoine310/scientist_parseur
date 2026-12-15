import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_packages import packages
from rtlprep.native_type_paths import layouts
from scripts.check_rq_native_types import verify


def test_nested_type_layouts(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
package p;
  typedef logic [0:2] elem_t;
endpackage
package q;
  typedef union packed {p::elem_t original; logic [2:0] bits;} choice_t;
  typedef struct packed {choice_t [1:0] chunks; logic tail;} packet_t;
endpackage
module top(input q::packet_t data); endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    old = packages(design, tmp_path, native)
    assert "p::elem_t" not in old["declarations"]
    result = layouts(design, tmp_path, native, old)
    assert verify(result, old) == (3, 2, 2)
    records = result["types"]
    assert records["p::elem_t"]["layout"]["right"] == 2
    fields = records["q::packet_t"]["layout"]["fields"]
    assert [r["offset"] for r in fields] == [1, 0]
    assert fields[0]["layout"]["element"]["target"] == "q::choice_t"
    records["q::choice_t"]["layout"]["fields"][0]["offset"] = 1
    with pytest.raises(AssertionError):
        verify(result, old)
    old["uses"].clear()
    with pytest.raises(ValueError, match="changed package"):
        layouts(design, tmp_path, native, old)
