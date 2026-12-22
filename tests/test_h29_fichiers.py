from copy import deepcopy
from hashlib import sha256
import json

import pytest

from rtlprep.file_context import contexts, index
from rtlprep.operator_lookup import encode
from scripts.h28_accounting import slots
from scripts.h28_oracle import answers
from scripts.h28_prepare import schedule
from scripts.h29_audit import check_schedule, compare
from scripts.h29_prepare import forecast
from scripts.h29_reader import recover
from scripts.h29_reference import upward


CODE = b"""module test;
  always_comb begin
    u = v;
    if (ready) u &= mask;
    else if (b) u = 0;
  end
  assign visible = u;
endmodule
"""
EXTRA = b'// "always_comb begin" \xc3\xa0 part \nmodule other;\n\nendmodule\n'
FILES = {"S": ("test.sv", CODE), "T": ("other.sv", EXTRA)}


def test_file_context_without_elaboration():
    pytest.importorskip("pyslang")
    views, receipts, differences = contexts(FILES)
    assert differences == {}
    assert receipts == {"test.sv": {2: upward(CODE, 2, 6)}, "other.sv": {}}
    assert index(receipts["test.sv"]) == "@2 u | =3.7 &=4.18/4.5T =5.19/4.5F/5.10T\n"
    for arm, msg in views.items():
        compare(msg, arm == "I", FILES, receipts)
        assert [r[2] for r in recover(msg, indexed=arm == "I")] == [CODE, EXTRA]


@pytest.mark.parametrize("old,new", [
    (b"/4.5F", b"/4.5T"), (b"/4.5F", b""), (b"/4.5F/5.10T", b"/5.10T/4.5F"),
    (b"@2 u", b"@2 v"), (b" &=4.18/4.5T", b""), (b"=3.7", b"=3.7 =3.7"),
    (b"=3.7", b"=3.8"), (b"3     u", b"4     u"), (b"7   assign", b"7  assign"),
    (b"4.5T", b"4.5?"), (b"[T ", b"[S "), (b"other.sv", b"new.sv"),
    (b"=3.7", b"=5.19"), (b"part ", b"part"), (b"visible", b"hidden"),
])
def test_corrupt_file_or_index_rejected(old, new):
    pytest.importorskip("pyslang")
    views, _, _ = contexts(FILES)
    altered = views["I"].replace(old, new, 1)
    assert altered != views["I"]
    with pytest.raises(ValueError):
        compare(altered, True, FILES, {"test.sv": {2: upward(CODE, 2, 6)}, "other.sv": {}})


@pytest.mark.parametrize("raw", [
    b"always_comb x = y;\n", b"always_comb begin x = y;\n", b"always_comb begin x = `MAC; end\n",
    b"always_comb begin x = ; end\n", b"always_comb begin assert(a); y=x; end\n",
    b"always_comb begin end\n", b"a\r\n", b"missing last LF", b"\x00\n",
    b"always_comb begin x=y; end always_comb begin w=z; end\n",
])
def test_fail_closed_inputs(raw):
    pytest.importorskip("pyslang")
    with pytest.raises(ValueError):
        contexts({"": ("test.sv", raw)})


def test_literal_boundary_is_visible():
    pytest.importorskip("pyslang")
    code = b"always_comb begin\ncasez (sel)\n2'b1?: y=a;\ndefault:y=b;\nendcase\nend\n"
    views, w, diff = contexts({"": ("wild.sv", code)})
    assert w["wild.sv"][1] == upward(code, 1, 6)
    assert diff["wild.sv"][0]["physical_only_starts"] == [code.index(b"?")]
    assert b"/2.1C0" in views["I"] and b"/2.1C1" in views["I"]
    assert recover(views["I"], indexed=True)[0][2] == code


def test_reader_without_eda():
    raw = b"1 wire a; \n2 // comment\n3 \n"
    header = "RTL numéroté, une ligne par numéro.\n".encode()
    assert recover(header+raw, indexed=False) == [("", "", b"wire a; \n// comment\n\n", {})]
    for broken in (raw[:-1], raw.replace(b"1 ", b"2 "), raw+raw, raw+b"@1 x | =1.1\n"):
        with pytest.raises(ValueError):
            recover(header+broken, indexed=False)


@pytest.mark.parametrize("field,bad", [
    ("case", "foreign"), ("arm", "N"), ("arm", "B"), ("passage", True), ("passage", 2),
    ("sha256", "wrong"),
])
def test_pairing_order(field, bad):
    cases = {k: {"order": "AI", "arms": {a: {"sha256": k+a} for a in "ANI"}} for k in answers()}
    grid = schedule(cases)
    check_schedule(cases, grid)
    grid[0][field] = bad
    with pytest.raises(ValueError):
        check_schedule(cases, grid)
    with pytest.raises(ValueError):
        check_schedule(cases, grid[1:])


def test_frozen_plan_and_estimate():
    from scripts.h29_plan import HOME, PIN, validate
    raw = (HOME/"plan.json").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    m = validate(raw)
    grid = slots(m, PIN)
    assert len(grid) == 68 and {s["arm"] for s in grid.values()} == {"A", "I"}
    assert len(m["files"]) == 13
    files = [f for batch in m["files"].values() for f in batch]
    assert len(files) == len({f["file"] for f in files}) == 16
    assert [sum(f[k] for f in files) for k in ("lines", "octets", "blocks", "writes")] == [
        4220, 168353, 42, 179]
    assert m["scheduled_input_tokens"] == 379528
    assert forecast(m) == dict(authorized=False, calls=68, scenario_output=21824,
                               scenario_nusd=488648000, output_cap=2048, full_outputs_nusd=1075848000,
                               input_ceiling=32768, exact_provider_counts=False)
    for position in range(68):
        modified = deepcopy(m)
        modified["schedule"][position]["arm"] = "N"
        with pytest.raises(ValueError):
            validate(encode(modified))
    changed = json.loads(raw)
    changed["cases"]["mux1"]["arms"]["A"]["sha256"] = "0"*64
    with pytest.raises(ValueError):
        forecast(changed)


def test_unnumbered_preserves_nested_tags_and_blank_lines():
    from scripts.h29_prepare import unnumbered

    class Counting:
        def encode_ordinary(self, text):
            assert text == "prompt\n\n\nS first.sv\na\n\n\nT last.sv\nb\n"
            return [1, 2]

    files = {"lsu": {"S": ("first.sv", b"a\n\n"), "T": ("last.sv", b"b\n")}}
    assert unnumbered(Counting(), files, {"lsu0": ("cpu", b"prompt\n\n", b"")}) == {
        "two_passes": {"cpu": 4}, "scheduled": False, "tokens": 4}
