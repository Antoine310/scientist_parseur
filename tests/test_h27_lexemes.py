from hashlib import sha256
import json

import pytest

from rtlprep.control_sharing import ProcessContext
from rtlprep.lexical_context import compact, pages, words
from rtlprep.operator_lookup import encode
from scripts.h27_lexical_reader import assemble, recover


def context():
    case = [[4, 17, 1], "label1", ["case", "(", "x", ")"],
            [["pkg", "::", f"tag_{n}", ":"] for n in range(90)] + [["default", ":"]]]
    action = ["Break", [4, 20, 1], ["break", ";"], [case]]
    return ProcessContext(dict(meta=dict(file="réel.sv"), writes=[
        [9, [4, 19, 3], ["v", "[", "i", "]"], "=", ['"a b"', "&&", "en"], [case], [action]]
    ])).read()


def pin(data):
    return sha256(data).hexdigest()


def test_lexical_boundaries_and_last_label():
    original = context()
    small = compact(original)
    data = json.loads(small)
    assert data["writes"][0][4] == ['"a b"', "&&", "en"]
    assert data["guards"][0][2][-1] == "default :"
    assert data["guards"][0][2][-2] == "pkg :: tag_89 :"
    assert data["actions"][0][2] == "break ;"
    assert recover(small, pin(original)) == original
    with pytest.raises(ValueError):
        recover(small.replace(b"tag_89", b"tag_88"), pin(original))
    with pytest.raises(ValueError):
        recover(small.replace(b"pkg ::", b"pkg  ::"), pin(original))


@pytest.mark.parametrize("v", [[], [""], ["a b"], ["a\tb"], ["x\n"], ["\u00a0en"], ["\\a b"]])
def test_literal_fallback(v):
    assert words(v) == v


def test_unambiguous_delimiters_and_literals():
    assert words(["pkg", "::", "C", "[", "3", ":", "0", "]"]) == "pkg :: C [ 3 : 0 ]"
    with pytest.raises(ValueError):
        words([True])


def test_budgeted_transport():
    raw = compact(context())
    chunks = list(pages(raw, len, 315))
    assert len(chunks) > 2 and max(map(len, chunks)) <= 315
    assert assemble(chunks, pin(raw)) == raw
    for invalid in [[], chunks[:-1], chunks[::-1], [chunks[0]]+chunks, chunks+[chunks[-1]]]:
        with pytest.raises(ValueError):
            assemble(invalid, pin(raw))
    with pytest.raises(ValueError, match="below envelope"):
        list(pages(raw, len, 30))
    with pytest.raises(ValueError):
        list(pages(raw, lambda _: False))


@pytest.mark.parametrize("field,value", [("stop", "end"), ("start", False), ("page", 1),
                                           ("bytes", 2), ("fragment", "Z"), ("sha256", "0"*64)])
def test_fragment_metadata(field, value):
    raw = compact(context())
    chunks = list(pages(raw, len, 320))
    chunks[0] = encode(dict(json.loads(chunks[0]), **{field: value}))
    with pytest.raises(ValueError):
        assemble(chunks, pin(raw))


def test_selector_pins_scope_and_receipt(monkeypatch):
    from scripts.h27_select import PINS, select

    b = dict(meta=dict(instance="fake", process=9, H26=["refused", "conversion"]),
             writes=[[10, [2, 4, 5], ["q"], "=", ["v"], [], []],
                     [24, [2, 8, 1], ["r"], "=", ["u"], [], []]])
    cat = encode([b])
    monkeypatch.setitem(PINS, "fixture", pin(cat))
    parts, receipt = select(cat, "fixture", "fake", 9, 24, len, 4096)
    assert receipt["mode"] == "complete" and len(parts) == 1
    assert [r[0] for r in json.loads(parts[0])["writes"]] == [24]
    frames, info = select(cat, "fixture", "fake", 9, None, len, 240)
    assert info["mode"] == "assemble_first" and max(info["tokens"]) <= 240
    recovered = json.loads(assemble(frames, info["sha256"]))
    assert len(recovered["writes"]) == 2 and recovered["meta"]["H26"][0] == "refused"
    with pytest.raises(ValueError):
        select(cat+b" ", "fixture", "fake", 9, 24, len, 4096)
