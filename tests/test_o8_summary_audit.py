"""Mutation tests for the independent reader, without an elaborator."""
import pytest

from scripts.audit_o8_summaries import compare, parse, source


TEXT = """NegEdge lanes.a.clk @ "lanes.sv":3
W1 = lanes.a.data ^ lanes.a.MASK[logic signed[3:0] -> logic[3:0], bits=1110, decl="lanes.sv":1, init="lanes.sv":1] @ "lanes.sv":4:13
W2 = lanes.a.data & lanes.a.MASK[logic signed[3:0] -> logic[3:0], bits=1110, decl="lanes.sv":1, init="lanes.sv":1] @ "lanes.sv":5:16
If lanes.a.en && lanes.a.clear => W1 then W2 | last W2
If !lanes.a.en && lanes.a.clear => W2 | last W2
If lanes.a.en && !lanes.a.clear => W1 | last W1
If !lanes.a.en && !lanes.a.clear => no local write"""


def test_reader():
    routes = parse("lanes.a", TEXT, "1110", 1)
    assert routes == {(0, 0): [], (1, 0): [("^", 14)], (0, 1): [("&", 14)],
                      (1, 1): [("^", 14), ("&", 14)]}
    for key in ("off", "on", "lanes"):
        source(key)


@pytest.mark.parametrize("old,new", [
    ("NegEdge", "PosEdge"), ("signed", "unsigned"), ("1110", "0011"),
    ("4:13", "4:12"), ("lanes.a.data", "lanes.b.data"), (" ^ ", " & "),
    ("W1 then W2", "W2 then W1"), ("last W2", "last W1"), ("!lanes.a.en", "lanes.a.en"),
    ("no local write", "W1 | last W1"), ('init="lanes.sv":1', 'init="lanes.sv":12')
])
def test_mutations(old, new):
    with pytest.raises((AssertionError, ValueError)):
        parse("lanes.a", TEXT.replace(old, new, 1), "1110", 1)


def test_trace_population_and_value():
    summaries = [dict(target="lanes.ghost", status="not_in_view")]
    lines = []
    for name, mask in (("lanes.a", 14), ("lanes.b", 3)):
        text = TEXT.replace("lanes.a", name).replace("1110", format(mask, "04b"))
        if mask == 3:
            text = text.replace('init="lanes.sv":1', 'init="lanes.sv":12')
        summaries.append(dict(target=name+".q", text=text, status="local_paths",
                              matching_items=1, scope="No local write does not prove retention"))
        for i in range(64):
            data, en, clear = i % 16, i >> 5, (i >> 4) % 2
            value = (data & mask) if clear else (data ^ mask) if en else 7
            lines.append(f"OBS {name} {en} {clear} {data} 7 {value}")
    assert compare("lanes", summaries, lines)["observed"] == 128
    for bad in (lines[1:], lines+lines[:1], [lines[0][:-1]+"6", *lines[1:]]):
        with pytest.raises(AssertionError):
            compare("lanes", summaries, bad)
