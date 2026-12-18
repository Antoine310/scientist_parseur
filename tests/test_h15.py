import json

import pytest

from rtlprep.operator_lookup import encode
from scripts.h15_compare import BASE
from scripts.h15_tables import render, restore


def sample():
    port = dict(parent="a", instance="a.child", direction="In",
                producer_symbol=["a", 0], consumer_symbol=["a.child", 1],
                readers=[["a.child", 3], ["external", 2]], writers=[],
                signal="a.x", status="reader_only")
    refused = dict(parent="a", instance="a.child", direction="In",
                   source=None, refusal="no_expression", status="excluded")
    fact = dict(slot=1, lhs=["a", "[", "i", "]"], rhs=["quoted name", ""],
                guards=[{"arm": "no"}, {"arm": "no"}], timing={"status": "unknown"})
    decision = dict(status="refused", reason="partial_target")
    return dict(items=[port, refused, dict(port, direction="Out"), port],
                facts={"a": {"1": fact, "2": dict(fact, slot=2, rhs=[])}, "b": {}},
                decisions={"a": {"1": decision, "2": decision}, "b": {}},
                metadata={"punctuation": "\n\tΩ"})


def test_round_trip():
    report = sample()
    expected = encode(report)
    text = render(report)
    assert '"P0"' in text and '"C1"' in text and '".x"' in text
    assert text.count("\nGUARD ") == text.count("\nDECISION ") == 1
    assert encode(restore(text)) == expected == encode(report)
    assert render(json.loads(expected)) == text


@pytest.mark.parametrize("old,new", [
    ('"guards":[0,0]', '"guards":[0,-1]'),
    ('"timing":0', '"timing":2'),
    ("GUARD [0,", "GUARD [1,"),
    ('["1","2"]', '["1","1"]'),
    ('"P0"', '"P-1"'),
    ('"_index":1', '"_index":0'),
])
def test_bad_references(old, new):
    text = render(sample())
    assert old in text
    with pytest.raises(ValueError):
        restore(text.replace(old, new, 1))


def test_distinct_types():
    report = sample()
    report["items"] = [dict(report["items"][0], flag=x) for x in (False, 0, None, "")]
    assert encode(restore(render(report))) == encode(report)


def test_invalid_slot():
    report = sample()
    report["facts"]["a"]["1"]["slot"] = 2
    with pytest.raises(ValueError, match="slot"):
        render(report)


def test_frozen_inputs():
    plan = json.loads((BASE.parent/"h15"/"plan.json").read_bytes())
    ref = json.loads((BASE.parent/"h14"/"plan.json").read_bytes())
    rows = plan["prompts"]
    assert [r for r in rows if r["a"] != "F"] == ref["prompts"]
    assert [(r["i"], r["a"]) for r in rows] == [(i, a) for i in range(12) for a in "AEF"]
    assert len({r["sha"] for r in rows}) == 36
    assert {a: sum(r["n"] for r in rows if r["a"] == a) for a in "AEF"} == plan["totals"]
    assert plan["totals"] == {"A": 289440, "E": 525348, "F": 213360}


def test_valid_but_changed_payload():
    from hashlib import sha256
    doc = sample()
    digest = sha256(encode(doc)).hexdigest()
    text = render(doc)
    assert restore(text, digest) == doc
    with pytest.raises(ValueError, match="report digest"):
        restore(text.replace("partial_target", "different"), digest)
