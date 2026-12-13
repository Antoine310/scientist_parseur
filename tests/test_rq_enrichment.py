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
