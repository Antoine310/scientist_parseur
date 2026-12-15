from copy import deepcopy
import pytest

from rtlprep.manifest import Design
from rtlprep.native_bindings import bindings
from rtlprep.native_census import census
from rtlprep.native_hierarchy import project


def test_native_port_partition_and_identity(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module child(input logic a, output wire b);
  assign b = a;
endmodule
module top(input logic a, output wire b);
  child direct(a,b);
  child inverted(~a,);
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native, hierarchy = census(design, tmp_path), project(design)
    got = bindings(design, hierarchy, native)
    assert got["totals"] == {"bound": 2, "expression_UnaryOp": 1, "no_expression": 1}
    assert [x.get("signal") for x in got["items"]] == ["top.a", "top.b", None, None]
    changed = deepcopy(hierarchy)
    changed["instances"][1]["ports"][0]["name"] = "other"
    with pytest.raises(ValueError, match="child port"):
        bindings(design, changed, native)
    native["instances"]["top.direct"]["sites"].pop()
    with pytest.raises(ValueError, match="native reference"):
        bindings(design, hierarchy, native)
