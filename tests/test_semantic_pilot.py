import pytest

from rtlprep.scope_sites import enclosing, named_blocks


def test_syntactic_scopes():
    pytest.importorskip("pyslang")
    report = named_blocks('begin : a\n // end\n begin : b\n "end"\n end\nend')
    assert [b["name"] for b in enclosing(report, 4, 4)] == ["a", "b"]
    assert enclosing(report, 3, 4) is None
    for raw in ("begin : a", "end"):
        assert enclosing(named_blocks(raw), 1, 1) is None
