from hashlib import sha256
from importlib.util import find_spec

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.process_events import build
from rtlprep.signal_context import SCHEMA, TIMED


@pytest.fixture(params=["manual", "native"] if find_spec("pyslang") else ["manual"])
def example(tmp_path, request, monkeypatch):
    text = "always_ff @(posedge clk) q <= d;"
    (tmp_path/"t.sv").write_text(text)
    span = lambda a, b: [[0, 1, text.index(a)+1], [0, 1, text.index(b)+1]]
    words = "always_ff @ ( posedge clk ) q <= d ;".split()
    if request.param == "manual":
        # Separate lexical oracle for the unit job without EDA dependencies.
        def manual(raw):
            assert raw == text.encode()
            tokens = {}
            pos = 0
            for word in words:
                pos = text.index(word, pos)
                kind = "Identifier" if word in ("clk", "q", "d") else "Other"
                tokens[1, pos+1] = (pos, kind, word)
                pos += len(word)
            return tokens, 0

        monkeypatch.setattr("rtlprep.process_events.lex", manual)
    ids = dict(configuration_id="c", population_sha256="p")
    w = dict(slot=3, instance="u", span=span("q", "d;"), operator="<=", lhs=["q"], rhs=["d"])
    view = dict(ids, schema=SCHEMA, facts={"u": {"3": w}}, files=["t.sv"],
                checksums={"t.sv": sha256(text.encode()).hexdigest()})
    proc = dict(status="matched", slot=1, span=span("always_ff", ";"), procedure="AlwaysFF",
                tokens=len(words), tokens_sha256=digest(words))
    edge = dict(status="matched", slot=2, span=span("posedge", "clk"), edge="PosEdge",
                tokens=2, tokens_sha256=digest(["posedge", "clk"]))
    report = dict(ids, schema="native_process_spans_v1", items={"u": [proc, edge]},
                  relations={"u": [[2, 1], [3, 1]]})
    return view, report


def test_event(tmp_path, example):
    view, report = example
    result = build(tmp_path, view, report)
    assert result["schema"] == TIMED and "timing" not in view["facts"]["u"]["3"]
    info = result["facts"]["u"]["3"]["timing"]
    assert info["status"] == "edge_nba_if_reached" and info["events"] == [["posedge", "clk", 2]]
    report["items"]["u"][1]["status"] = "iff"
    assert build(tmp_path, view, report)["facts"]["u"]["3"]["timing"]["status"] == "unresolved_event"


@pytest.mark.parametrize("reason", ["population mismatch", "owner identity", "duplicate slot",
                                    "token drift", "NBA token drift", "event coordinate or edge"])
def test_drift(tmp_path, example, reason):
    view, report = example
    if reason == "population mismatch":
        report["configuration_id"] = "foreign"
    elif reason == "owner identity":
        report["relations"]["u"][1][1] = 2
    elif reason == "duplicate slot":
        report["relations"]["u"].append([3, None])
    elif reason == "token drift":
        report["items"]["u"][0]["tokens"] += 1
    elif reason == "NBA token drift":
        view["facts"]["u"]["3"]["rhs"] = ["x"]
    else:
        report["items"]["u"][1]["edge"] = "NegEdge"
    with pytest.raises(ValueError, match=reason):
        build(tmp_path, view, report)


@pytest.mark.parametrize("extra", ["# 1", "@ ( clk )", "wait ( b )", "fork"])
def test_secondary_controls(extra):
    from rtlprep.process_events import header
    tokens = ("always @ ( posedge clk ) "+extra+" q <= d ;").split()
    assert header(tokens, [(dict(slot=2, edge="PosEdge"), 3, 4, "Identifier")]) is None


def test_complex_event():
    from rtlprep.process_events import header
    tokens = "always @ ( posedge clk [ 0 ] ) q <= d ;".split()
    assert header(tokens, [(dict(slot=2, edge="PosEdge"), 3, 7, "CloseBracket")]) is None


def wrapped(report):
    edge = report["items"]["u"][1]
    words = ["@", "(", "posedge", "clk", ")"]
    edge.update(span=[[0, 1, 11], [0, 1, 24]], tokens=5, tokens_sha256=digest(words))
    return edge


def test_native_single_control_receipt(tmp_path, example):
    view, report = example
    wrapped(report)
    timing = build(tmp_path, view, report)["facts"]["u"]["3"]["timing"]
    assert timing["events"] == [["posedge", "clk", 2]]
    assert timing["status"] == "edge_nba_if_reached"


@pytest.mark.parametrize("mutation", ["edge", "digest"])
def test_wrapped_drift(tmp_path, example, mutation):
    view, report = example
    edge = wrapped(report)
    if mutation == "edge":
        edge["edge"] = "NegEdge"
    else:
        edge["tokens_sha256"] = digest(["posedge", "clk"])
    with pytest.raises(ValueError, match="event coordinate or edge" if mutation == "edge" else "token drift"):
        build(tmp_path, view, report)


@pytest.mark.parametrize("expression", ["negedge ck", "posedge ck", "posedge a [ 0 ]",
                                        "posedge ck iff en", "posedge a or negedge b",
                                        "posedge ( ck )", "posedge ck . port"])
def test_control_shape(tmp_path, example, monkeypatch, expression, request):
    view, report = example
    proc, edge = report["items"]["u"]
    words = ("always @ ( "+expression+" ) q <= d ;").split()
    text = " ".join(words)
    (tmp_path/"t.sv").write_text(text)
    view["checksums"]["t.sv"] = sha256(text.encode()).hexdigest()
    tokens = {}
    pos = 1
    for word in words:
        tokens[1, pos] = (pos-1, "Identifier" if word == "ck" else "Other", word)
        pos += len(word)+1
    if request.node.callspec.params["example"] == "manual":
        monkeypatch.setattr("rtlprep.process_events.lex", lambda raw: (tokens, 0))
    def loc(i):
        return [0, *list(tokens)[i]]
    proc.update(procedure="Always", span=[loc(0), loc(-1)], tokens=len(words), tokens_sha256=digest(words))
    edge.update(edge="NegEdge" if words[3] == "negedge" else "PosEdge",
                span=[loc(1), loc(-5)], tokens=len(words)-5, tokens_sha256=digest(words[1:-4]))
    view["facts"]["u"]["3"]["span"] = [loc(-4), loc(-2)]
    timing = build(tmp_path, view, report)["facts"]["u"]["3"]["timing"]
    if expression in ("posedge ck", "negedge ck"):
        assert timing["events"] == [[words[3], "ck", 2]]
    else:
        assert timing["status"] == "unsupported_control"


def test_wrapped_scope_and_legacy(tmp_path, example):
    view, report = example
    edge = wrapped(report)
    old = build(tmp_path, view, report, legacy_pairs_only=True)
    assert old["facts"]["u"]["3"]["timing"]["status"] == "unsupported_control"
    report["items"]["u"].append(dict(edge, slot=4))
    report["relations"]["u"].append([4, 1])
    assert build(tmp_path, view, report)["facts"]["u"]["3"]["timing"]["status"] == "unsupported_control"


def test_shifted_five_tokens(tmp_path, example):
    view, report = example
    edge = wrapped(report)
    edge.update(span=[[0, 1, 12], [0, 1, 26]], tokens_sha256=digest(["(", "posedge", "clk", ")", "q"]))
    assert build(tmp_path, view, report)["facts"]["u"]["3"]["timing"]["status"] == "unsupported_control"
