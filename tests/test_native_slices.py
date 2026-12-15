import pytest

from rtlprep.manifest import Design
from rtlprep.native_bindings import bindings
from rtlprep.native_census import census
from rtlprep.native_hierarchy import project
from rtlprep.native_slices import slices
from scripts.check_rq_native_slices import verify


def test_nested_slices(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module child(input logic [2:0] a, output wire b); assign b = a[1]; endmodule
module top(input logic i, output wire [0:3] out);
  typedef struct packed {logic [2:0] hi; logic [1:0] lo;} item_t;
  item_t [0:1] data;
  logic [2:0] arr [4:5];
  child c(data[0].hi, out[2]);
  child d(data[i].hi, );
  child e(arr[5], );
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native, hierarchy = census(design, tmp_path), project(design)
    old = bindings(design, hierarchy, native)
    result = slices(design, hierarchy, native, old)
    verify(result, old)
    rows = result["items"]
    assert [(r["signal"], r["offset"], r["width"]) for r in rows if "signal" in r] == [
        ("top.data", 7, 3), ("top.out", 1, 1), ("top.arr", 0, 3)]
    assert rows[2]["refusal"] == "unresolved"
    assert rows[4]["steps"][0]["index"] == 5
    rows[0]["steps"][1]["offset"] = 0
    with pytest.raises(AssertionError):
        verify(result, old)
    old["items"].pop()
    with pytest.raises(ValueError, match="changed bindings"):
        slices(design, hierarchy, native, old)
