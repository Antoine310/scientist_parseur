import pytest

from rtlprep.rq_enrichment import obstacles


def test_nested_causes_and_refusal():
    src = {"kind": "Conversion", "operand": {"kind": "NamedValue"}}
    view = {"kind": "conversion", "operand": {"kind": "signal"}}
    assert list(obstacles(src, view, lambda _: None, "/a")) == [
        ("/a", "Conversion"), ("/a/operand", "reference")]
    assert list(obstacles(src, view, lambda _: "top.q", "/a")) == [("/a", "Conversion")]
    assert list(obstacles(src, {"kind": "unsupported"}, None, "/a")) == [("/a", "unsupported")]


def test_no_silent_zip():
    with pytest.raises(ValueError):
        list(obstacles({"kind": "Concatenation", "operands": [{}]}, {"operands": []}, None, ""))


def test_conversion_types_are_distinct():
    from rtlprep.rq_enrichment import conversion, type_record
    assert conversion({"type": "logic[9:4]", "operand": {"type": "int"}}) == {
        "source": dict(raw="int", width=32, bounds=[31, 0], signed=True, four_state=False),
        "destination": dict(raw="logic[9:4]", width=6, bounds=[9, 4], signed=False, four_state=True)}
    for raw in (None, "bit[0:7]", "opaque", "x"*129):
        assert "refusal" in type_record(raw)
    assert type_record("integer")["four_state"] is True
