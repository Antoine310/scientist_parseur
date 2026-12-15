import pytest

from rtlprep.native_register_bodies import substitute
from rtlprep.native_spans import Refused


def test_nested_arguments_and_default():
    template = "`define CELL ( q , d , c = `CLOCK ) always_ff @ ( posedge c ) begin q <= d ; end".split()
    call = "`CELL ( out , f ( a , b ) )".split()
    assert substitute(template, template.index("always_ff"), call, 0, "CELL", {"`CLOCK": "ck"}) == (
        "always_ff @ ( posedge ck ) begin out <= f ( a , b ) ; end".split())
    with pytest.raises(Refused, match="default"):
        substitute(template, template.index("always_ff"), call, 0, "CELL", {})
    with pytest.raises(Refused, match="header"):
        substitute(template, template.index("always_ff"), call, 0, "OTHER", {})


def test_refuse_directive():
    template = "`define CELL ( q ) always_ff begin `ifdef A q <= d ; `endif end".split()
    with pytest.raises(Refused, match="unsupported"):
        substitute(template, template.index("always_ff"), "`CELL ( x )".split(), 0, "CELL", {})
