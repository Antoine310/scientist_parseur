import pytest

from scripts.rtl_blocks import retrieve

pytest.importorskip("pyslang")


def test_syntax_and_collisions():
    files = {"m": '// m u();\nm #(.B(f(2))) u(\n .x(")"), /* ; */\n .y(f(1)));\n',
             "n": "other u(.p(p)); other v(.b(b));"}
    result = retrieve(files, [["top.u", "x"], ["top.v", "b"]])
    assert result["candidates"] == {"u": 2, "v": 1}
    assert result["blocks"]["m"] == [dict(name="u", first=2, last=4)]
    assert len(result["excerpt"]["n"]) == 1
    assert result["excerpt"]["m"][0] == "2 m #(.B(f(2))) u("


@pytest.mark.parametrize("text", ['string s="m u();";', "m u(.x(x);", "m u[2]();",
                                  "m u2();", "call(u());"])
def test_missing(text):
    r = retrieve({"a": text}, [["top.u", "d"]])
    assert r["candidates"] == {"u": 0} and not r["excerpt"]


def test_ignore_port_and_parent():
    files = {"f": "m u(.a(a),.b(b));"}
    assert retrieve(files, [["a.u", "a"]]) == retrieve(files, [["b.u", "b"]])
