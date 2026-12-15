import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_identifiers import identifiers
from rtlprep.native_constructs import constructs
from scripts.check_rq_native_constructs import verify


def test_descending_indices(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""module top(input logic a);
for (genvar n = 5; n > 0; n -= 2) begin : g
  localparam int OTHER = 0;
  wire [1:0] pair = {2{a}};
end
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    ids = identifiers(design, tmp_path, native)
    result = constructs(design, tmp_path, native)
    verify(result, native, ids)
    links = result["links"]["top"]
    assert [(r["name"], r["index"]) for r in links] == [("n", 5), ("n", 3), ("n", 1)]
    links[1]["index"] = 5
    with pytest.raises(AssertionError):
        verify(result, native, ids)
