from copy import deepcopy
from hashlib import sha256
import json

import pytest

from rtlprep.control_sharing import ProcessContext, open_process
from rtlprep.operator_lookup import encode
from scripts.h27_contexts import direct, summarize
from scripts.h27_reader import restore


def block():
    first = [[0, 3, 5], "then", ["if", "(", "ready", ")"], []]
    other = deepcopy(first)
    other[1] = "else"
    nested = [[0, 4, 7], "item1", ["case", "(", "tag", ")"], [["A", ":"], ["B", ":"]]]
    action = ["Break", [0, 8, 3], ["break", ";"], [other]]
    return dict(meta=dict(instance="top.i", process=4, H21=["refused", "target"],
                          H26=["refused", "target"], scope="syntax_only_not_execution"),
                writes=[[10, [0, 5, 5], ["y"], "=", ["x"], [first, nested], [action]],
                        [21, [0, 7, 5], ["y"], "=", ["0"], [other], [action]]])


def pin(data):
    return sha256(data).hexdigest()


@pytest.mark.parametrize("share", [True, False])
@pytest.mark.parametrize("slot,n", [(None, 2), (10, 2), (21, 1)])
def test_scope_and_roundtrip_without_source(share, slot, n):
    b = block()
    ctx = ProcessContext(b)
    rows = [r for r in b["writes"] if slot is None or r[0] == slot]
    original = direct(b, rows, "all" if slot is None else slot)
    raw = ctx.read(slot, share=share)
    assert restore(raw, pin(original)) == original
    msg = json.loads(raw)
    assert len(msg["actions"]) == 1
    assert len(msg.get("guards", [])) == (n if share else 0)
    assert msg["meta"]["total_writes"] == 2
    if slot == 21:
        assert b"case" not in raw
    assert ctx.read(slot, share=share, max_bytes=len(raw)) == raw
    with pytest.raises(ValueError, match="exceeds budget"):
        ctx.read(slot, share=share, max_bytes=len(raw)-1)


@pytest.mark.parametrize("change", ["role", "header", "unused", "missing", "label", "negative",
                                    "bool", "order", "repeated", "action", "refusal", "selection"])
def test_no_loss_or_unpriced_alternatives(change):
    b = block()
    original = direct(b, b["writes"], "all")
    msg = json.loads(ProcessContext(b).read())
    guards, rows = msg["guards"], msg["writes"]
    if change == "role":
        rows[0][-1][0][1] = "else"
    elif change == "header":
        guards[0][1][2] = "valid"
    elif change == "unused":
        guards.append([[0, 9, 2], ["if"], []])
    elif change == "missing":
        guards.pop()
    elif change == "label":
        guards[1][-1].reverse()
    elif change in ("negative", "bool"):
        rows[0][-1][0][0] = -2 if change == "negative" else False
    elif change == "order":
        rows.reverse()
    elif change == "repeated":
        rows.append(rows[1])
    elif change == "action":
        msg["actions"].clear()
    elif change == "refusal":
        msg["meta"]["H26"] = ["compiled", None]
    else:
        msg["meta"]["selected"] = 10
    with pytest.raises(ValueError):
        restore(encode(msg), pin(original))


def test_guard_equality_requires_location():
    b = block()
    b["writes"][1][5][0][0][1] = 18
    assert len(json.loads(ProcessContext(b).read())["guards"]) == 3


def test_process_and_slot_checks():
    b = block()
    raw = encode([b])
    ctx = open_process(raw, pin(raw), "top.i", 4)
    for slot in (False, 99, -1):
        with pytest.raises(ValueError):
            ctx.read(slot)
    for args in [(raw, pin(raw), "top.z", 4), (raw, pin(raw), "top.i", True),
                 (raw, "0"*64, "top.i", 4), (encode([b, b]), pin(encode([b, b])), "top.i", 4)]:
        with pytest.raises(ValueError):
            open_process(*args)
    b["writes"][1][-1] = []
    with pytest.raises(ValueError):
        ProcessContext(b)


def test_ties_and_adverse_results_count():
    data = [{"costs": {"P": [a, 2], "B": [b, 1]}} for a, b in [(1, 2), (1, 1), (4097, 1)]]
    score = summarize(data)
    assert score["paired"]["B"] == dict(cheaper=1, tie=1, dearer=1, difference=4095)
    assert score["totals"]["P"]["over4096"] == 1


def test_truncated_and_empty_action():
    b = block()
    msg = ProcessContext(b).read()
    trusted = pin(direct(b, b["writes"], "all"))
    with pytest.raises(ValueError):
        restore(msg[:-1], trusted)
    broken = json.loads(msg)
    broken["actions"] = [[]]
    with pytest.raises(ValueError):
        restore(encode(broken), trusted)
