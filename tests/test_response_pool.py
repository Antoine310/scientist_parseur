from scripts.check_shared_context import repetition


def test_repetition_respects_instance_slot_and_variant():
    page = {"facts": {"a": {"1": True, "2": True}, "b": {"1": True}}}
    extra = {"facts": {"a": {"1": 1, "2": True}}}
    assert repetition([page, page], [extra, {"status": "absent"}]) == dict(
        paths=6, endpoints=2, unique=4, repeated=4, shared_distinct=1, variant_sites=1, sites=3)


def test_exact_repeats_are_not_semantic_merges():
    from rtlprep.response_pool import pack

    value = {"rhs": ["x"*80, 1]}
    variant = {"rhs": ["x"*80, True]}
    data = pack([value, variant, value])
    assert data["pool"] == [value]
    assert data["answers"] == [{"$ref": 0}, variant, {"$ref": 0}]
    value["rhs"].clear()
    assert data["pool"][0]["rhs"]


def test_reject_ambiguous_values():
    import pytest
    from rtlprep.response_pool import pack

    for value in [[], [{"$ref": 4}], [{"a": [{"$ref": None}]}], [{2: "q"}], [{"v": 1.0}]]:
        with pytest.raises(ValueError):
            pack(value)


def test_reader_against_manual_packet_and_corruptions():
    from copy import deepcopy
    from hashlib import sha256
    import json
    import pytest
    from rtlprep.response_reader import rebuild

    raw = [{"a": "x"*64}, {"b": [False, None]}, {"a": "x"*64}]
    pin = sha256(json.dumps(raw, separators=(",", ":")).encode()).hexdigest()
    packet = dict(format="response_pool_v1", sha256=pin, pool=raw[:1],
                  legend="Replace each $ref object with pool[index] (zero based). Preserve order.",
                  answers=[{"$ref": 0}, raw[1], {"$ref": 0}])
    result = rebuild(packet, pin)
    result[0].clear()
    assert result[2] == raw[0] and rebuild(packet, pin) == raw
    for change in [{"$ref": i} for i in [True, -1, 1, None]] + [{"$ref": 0, "x": 1}]:
        bad = deepcopy(packet)
        bad["answers"][0] = change
        with pytest.raises(ValueError):
            rebuild(bad, pin)
    for edits in [dict(pool=[{"$ref": 0}]), dict(legend="new"), dict(pool=raw[:1]*2),
                  dict(answers=packet["answers"][1:]), dict(pool=[{"a": "y"*64}]),
                  dict(answers=packet["answers"][1:]+packet["answers"][:1])]:
        with pytest.raises(ValueError):
            rebuild(dict(packet, **edits), pin)
    with pytest.raises(ValueError):
        rebuild(packet, "b"*64)


def test_formats_escape_and_preserve_mixed_rows():
    import pytest
    from rtlprep.response_formats import render
    from rtlprep.response_pool import pack
    from rtlprep.response_reader import parse, rebuild

    rows = [{"a\nb": [None, "x\t\né", False]}, {}, {"pool 0": "y"*80}, {"b": "y"*80}]
    packet = pack(rows)
    for mode in ("text", "hybrid", "json", "table"):
        wire = render(packet, mode)
        assert parse(wire, mode) == packet
        assert rebuild(parse(wire, mode), packet["sha256"]) == rows
    with pytest.raises(ValueError):
        parse(render(packet, "text").replace(b"answers 0", b"answers 1"), "text")
    with pytest.raises(ValueError):
        parse(b'{"a":1,"a":2}', "json")
    with pytest.raises(ValueError):
        parse(render(packet, "table").replace(b'"rows":[[', b'"rows":[[-1,'), "table")


def test_balance_keeps_extra_cost_and_missing_bindings():
    from scripts.check_shared_context import balance

    class ByteCounter:
        def encode(self, text, **kwargs):
            return text.encode()

    row = balance(ByteCounter(), {"x": {"total": 12}}, [{}], {"request": 2, "total": 7},
                  {"missing": [], "unbound": [0], "complete": False}, "10")
    assert row["savings"]["x"] == -5 and row["grouped"] == 6 and row["exceeds_initial"]["x"]
    assert not row["complete"] and row["unbound"] == [0]
