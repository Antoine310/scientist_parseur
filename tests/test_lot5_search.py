from dataclasses import asdict
import json

import pytest

from rtlprep.hierarchy_search import Edge, MODES, Source, walk
from scripts.lot5_audit import check_path
from scripts.lot5_controls import RECEIVER, TOP, shadow
from scripts.lot5_oracles import CASES
from scripts.lot5_search import score


def edge(slot, target, *reads):
    return Edge(slot, (slot, 1), target, reads, False)


LOOP = [edge(1, "b", "a"), edge(2, "c", "b"), edge(3, "a", "c"), edge(4, "d", "b", "c")]


def test_shortest_but_no_edge_lost_or_repeated():
    result = walk(LOOP, "a", True, 4)
    assert result == {"distance": [(1, 1), (2, 2), (3, 3), (4, 2)], "frontier": []}
    assert walk(LOOP[::-1], "a", True, 4) == result
    assert walk(LOOP, "a", False, 2) == {"distance": [(2, 2), (3, 1)], "frontier": [1]}
    assert walk(LOOP, "x", False, 1) == {"distance": [], "frontier": []}


def test_parallel_writers_and_feedback_are_not_arbitrated():
    edges = [edge(1, "a", "b"), edge(2, "a", "a"), edge(3, "a", "c"), edge(4, "c")]
    assert walk(edges, "a", False, 1) == {"distance": [(1, 1), (2, 1), (3, 1)], "frontier": [4]}
    assert walk(edges, "a", True, 1)["distance"] == [(2, 1)]


@pytest.mark.parametrize("depth", [-1, 0, 33])
def test_depth_refusal(depth):
    with pytest.raises(ValueError, match="budget"):
        walk(LOOP, "a", True, depth)


def test_duplicate_ordinal():
    with pytest.raises(ValueError, match="duplicate"):
        walk(LOOP + [LOOP[1]], "a", True, 4)


@pytest.mark.parametrize("mutation", ["distance", "frontier", "sites", "symbol", "direction"])
def test_audit_rejects_bad_walk(mutation):
    row = json.loads(json.dumps(dict(walk=walk(LOOP, "a", True, 2), sites=[[1, 1, 1]],
                                    symbol="a", direction="In")))
    edges = {e.slot: asdict(e) for e in LOOP}
    check_path(row, edges, 2)
    if mutation in row["walk"]:
        row["walk"][mutation].clear()
    else:
        row[mutation] = {"sites": [], "symbol": "b", "direction": "Out"}[mutation]
    with pytest.raises(ValueError, match="walk drift"):
        check_path(row, edges, 2)


def test_physical_query_not_expanded_or_pooled_across_instances():
    rows = [dict(expected=want, lines={m: got for m in MODES})
            for want, got in [([4]*8, [4, 6]), ([], []), ([6], []), ([], [6])]]
    assert score(rows) == {m: dict(tp=1, fp=2, fn=1, exact=1) for m in MODES}


@pytest.mark.parametrize("key,queries,empty,physical,expanded", [
    ("cva6-rv64", 64, 18, 62, 215), ("cv32e40p", 44, 5, 45, 45)])
def test_oracle_denominators(key, queries, empty, physical, expanded):
    wanted = [lines for _, oracle in CASES[key].values() for lines in oracle.values()]
    assert len(wanted) == queries
    assert wanted.count([]) == empty
    assert sum(len(set(lines)) for lines in wanted) == physical
    assert sum(map(len, wanted)) == expanded


def test_active_homonym_and_renamed_parent():
    pytest.importorskip("pyslang")
    for name in ("renamed", "port_name_changed"):
        rows = shadow(TOP.replace("renamed", name), name)
        for row, at, child in zip(rows, (4, 6), ("first", "second"), strict=True):
            assert row["owner"] == "top." + child and row["actual"] == "top." + name
            assert row["symbol"] == row["owner"] + ".data"
            assert row["lines"] == dict(lexical=[4, 6, 10, 11, 12], syntax=[4, 6, 12],
                                        active_syntax=[at, 12], relations=[at])


def test_lexical_exact_tokens_and_direction():
    pytest.importorskip("pyslang")
    source = Source.parse(b"""module m(input wire a, aa, output wire b);
      assign b = aa; // a
      wire x;
      assign x = a;
    endmodule""")
    assert source.words["a"] == {4}
    stmt = source.statements[2, 14]
    assert stmt.target == "b" and stmt.reads == {"aa"}


@pytest.mark.parametrize("text", [RECEIVER*2, RECEIVER.replace("mid = data;", "mid =\ndata;")])
def test_unsupported_source_is_not_silently_empty(text):
    pytest.importorskip("pyslang")
    with pytest.raises(ValueError):
        Source.parse(text.encode())
