import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_identifiers import identifiers
from rtlprep.native_member_origin import recover, member_at
from scripts.check_rq_native_members import verify


def test_nested_member_and_macro(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""`define MEMBERS logic [2:0] data;
module top(output wire y);
  typedef struct packed { `MEMBERS } inner_t;
  typedef struct packed { inner_t child; } outer_t;
  outer_t rec;
  assign y = rec.child.data[1];
endmodule
""")
    design = Design(tmp_path / "design.json", "top", (src,), (), ())
    native = census(design, tmp_path)
    old = identifiers(design, tmp_path, native)
    result = recover(design, tmp_path, native, old)
    verify(result, native, old, tmp_path)
    assert {r["name"]: r["status"] for r in result["items"]["top"]} == {"child": "direct", "data": "macro"}
    old["items"]["top"].pop()
    with pytest.raises(ValueError, match="changed member"):
        recover(design, tmp_path, native, old)


def test_wrong_boundary():
    tokens = ([((1, 1), "."), ((1, 2), "field")], {(1, 1): 0, (1, 2): 1})
    for col, name in [(6, "fiel"), (8, "field")]:
        with pytest.raises(ValueError, match="member_end"):
            member_at(tokens, [0, 1, col], name)
