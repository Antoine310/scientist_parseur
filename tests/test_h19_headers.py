from copy import deepcopy

import pytest

from rtlprep.control_text import headers, render, view
from scripts.h19_headers import controls
from test_h19_paths import MIXED, fixture


def test_byte_control_and_line_receipts():
    frame = dict(header=dict(span=[[0, 1, 3], [0, 2, 2]], text="if (\nq)", last=")"), labels={})
    assert controls(frame, {0: [b"  if (\n", b"q) begin\n"]}) == {(0, 1), (0, 2)}
    for changed in ("if (\na)", "if (", "if (\nq", "if (\nq)end"):
        copy = deepcopy(frame)
        copy["header"]["text"] = changed
        with pytest.raises(ValueError):
            controls(copy, {0: [b"  if (\n", b"q) begin\n"]})


def test_invalid_selection():
    for selection in ([], [1, 1], [True], [-1]):
        with pytest.raises(ValueError, match="selection"):
            view(dict(schema="control_headers_v1"), "u", selection)


def test_select_shares_headers_but_not_arms(tmp_path):
    r = headers(*fixture(tmp_path, MIXED))
    slots = [w["slot"] for w in r["items"]]
    result = view(r, "top", slots[1:3])
    assert len(result["frames"]) == 5
    text = render(result)
    assert 'i=[0,2,1]' in text and '0,1:' in text
    assert text.count('if (b)') == 1
    assert text.index("item0 ") < text.index("default ") < text.index("item1 ")
    assert [p[2][-1][1] for p in result["paths"]] == ["then", "else"]
    with pytest.raises(ValueError, match="unknown"):
        view(r, "other", slots)
    r["items"][1]["path"][1]["arm"] = "else"
    with pytest.raises(ValueError, match="wrong header"):
        view(r, "top", slots)


def test_preserve_inside_wildcards_and_hex(tmp_path):
    src = """module top(input logic [11:0] sel, output logic y);
    always_comb unique case (sel) inside
      12'h7b2, 12'b1011_01??_????: y=1;
      default: y=0;
    endcase
    endmodule"""
    data = headers(*fixture(tmp_path, src))
    result = view(data, "top", [data["items"][0]["slot"]])
    text = render(result)
    assert "unique case (sel) inside" in text
    assert "12'h7b2, 12'b1011_01??_????:" in text
    assert "default:" in text


@pytest.mark.parametrize("spec,domain", [
    ("int i=3; i>=0; i--", (3, -1, -1)), ("int j=0; j<0; j++", (0, 0, 1)),
    ("int unsigned k=3; k>=0; k--", None), ("int i=1; i<10; i+=2", None),
    ("int i=1; i<big; i++", None), ("int i=0; i<4097; i++", None),
])
def test_domain_or_explicit_unknown(tmp_path, spec, domain):
    src = f"module top(input int big,output int q); initial for ({spec}) q=0; endmodule"
    data = headers(*fixture(tmp_path, src))
    frame, = [f for f in data["frames"] if f["family"] == "procedural_loop"]
    assert spec in frame["header"]["text"]
    if "+=" in spec:
        result = view(data, "top", [w["slot"] for w in data["items"]])
        assert sum(p[1:] == ["refused", "compound"] for p in result["paths"]) == 1
    if domain is None:
        assert frame["domain"] is None
    else:
        d = frame["domain"]
        assert (d["start"], d["stop_exclusive"], d["step"]) == domain


def test_unresolved_macro_header_is_not_a_complete_path(tmp_path):
    src = """`define TEST a
module top(input logic a, output logic q);
  always_comb if (`TEST) q=1; else q=0;
endmodule"""
    data = headers(*fixture(tmp_path, src))
    result = view(data, "top", [w["slot"] for w in data["items"]])
    assert [p[1] for p in result["paths"]] == ["partial", "partial"]
    assert "nonphysical_header" in render(result)
