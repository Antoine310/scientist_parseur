import pytest

from rtlprep.scope_sites import enclosing, named_blocks


def test_syntactic_scopes():
    pytest.importorskip("pyslang")
    report = named_blocks('begin : a\n // end\n begin : b\n "end"\n end\nend')
    assert [b["name"] for b in enclosing(report, 4, 4)] == ["a", "b"]
    assert enclosing(report, 3, 4) is None
    for raw in ("begin : a", "end"):
        assert enclosing(named_blocks(raw), 1, 1) is None


def test_parameters():
    pytest.importorskip("pyslang")
    from rtlprep.scope_values import elaborate

    source = b"module top #(parameter int Q=-2); endmodule"
    row = elaborate({"s.sv": source}, "top")["instances"]["top"]
    assert row["parameters"]["Q"]["value"] == -2
    assert row["parameters"]["Q"]["signed"]
    with pytest.raises(ValueError):
        elaborate({"s.sv": source.replace(b"int Q=-2", b"logic Q=1'bx")}, "top")
