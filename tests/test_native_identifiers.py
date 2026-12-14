import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_identifiers import identifiers
from scripts.check_rq_native_identifiers import verify


def test_distinct_field_declarations(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""module top(output wire y);
  typedef struct packed {logic bit_a;} t1;
  typedef struct packed {logic bit_a;} t2;
  t1 a;
  t2 b;
  assign y = a.bit_a | b.bit_a;
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    result = identifiers(design, tmp_path, native)
    verify(native, result, tmp_path)
    fields = [r for r in result["items"]["top"] if "use" in r]
    assert [r["declaration"][1] for r in fields] == [2, 3]
    assert [r["use"][1] for r in fields] == [6, 6]
    fields[0]["name"] = "bit"
    with pytest.raises(AssertionError):
        verify(native, result, tmp_path)
    native["total"] += 1
    with pytest.raises(ValueError, match="changed identifier"):
        identifiers(design, tmp_path, native)
