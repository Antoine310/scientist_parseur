import pytest

from rtlprep.nba_decisions import parse, project
from rtlprep.native_spans import Refused
from scripts.check_nba_decisions import audit_group


def example(text):
    words = ("always_ff @ ( posedge clk ) begin "+text+" end").split()
    stream = [([0, 1, i], w, "Identifier") for i, w in enumerate(words, 1)]
    writes = {}
    for i, w in enumerate(words):
        if w == "<=":
            a = i-4 if words[i-1] == "]" else i-1
            start = stream[a][0]
            writes[tuple(start)] = dict(slot=len(writes), lhs=words[a:i], operator=w,
                                         rhs=[words[i+1]], span=[start, stream[i+1][0]])
    return stream, writes


def orders(text):
    result = project(parse(*example(text)), "q")
    return [(route["ordered"], route["last"]) for route in result["paths"]]


def test_two_independent_tests_and_hold():
    assert orders("if ( a ) q <= x ; if ( b ) q <= y ;") == [
        ([0, 1], 1), ([0], 0), ([1], 1), ([], None)]


def test_exclusive_default_and_nested_else():
    assert orders("if ( a ) q <= x ; else q <= y ;") == [([0], 0), ([1], 1)]
    assert orders("if ( a ) if ( b ) q <= x ; else q <= y ;") == [([0], 0), ([1], 1), ([], None)]
    assert orders("q <= x ; if ( b ) q <= y ;") == [([0, 1], 1), ([0], 0)]
    assert orders("if ( b ) v <= y ; q <= x ;") == [([1], 1)]


def test_reject_partial_or_missing_writes():
    with pytest.raises(Refused, match="partial_target"):
        orders("q <= x ; q [ 0 ] <= y ;")
    stream, writes = example("q <= x ; q <= y ;")
    writes.popitem()
    with pytest.raises(Refused, match="unsupported_statement"):
        parse(stream, writes)
    with pytest.raises(Refused, match="unsupported_statement"):
        orders("repeat ( 2 ) q <= x ;")
    with pytest.raises(Refused, match="path_budget"):
        orders("if ( a ) q <= x ; "*8)


def test_reject_changed_rhs_and_bad_priority():
    stream, writes = example("q <= x ; q <= y ;")
    rule = project(parse(stream, writes), "q")
    rule["paths"][0]["last"] = 0
    with pytest.raises(AssertionError):
        audit_group(rule, dict(span=[stream[0][0], stream[-1][0]]), [])
    next(iter(writes.values()))["rhs"] = ["y"]
    with pytest.raises(ValueError, match="receipt drift"):
        parse(stream, writes)
