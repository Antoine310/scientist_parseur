from copy import deepcopy
import ctypes.util
from hashlib import sha256
import sys

import pytest

from scripts.h24_isolation import isolated
from scripts.h24_lexical import grade_file, pinned
from scripts.h24_lexical_reader import read


def sample():
    return dict(files=["a.sv"],
                tokens=[["IntegerLiteral", "01??", "file", [0, 3], None],
                        ["IntegerLiteral", "01??", "file", [0, 3], None],
                        ["Identifier", "expanded", "macro", [0, 9], [0, 15]]],
                physical=[[0, i, 1, i+1, "Question", "?", [["IntegerLiteral", 3, 7]], False,
                           False, []] for i in (5, 6)])


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="autonomous reading requires Linux and libseccomp")
def test_separate_interpreter_denial_and_explicit_prefix_abstention():
    assert isolated("lexical", sample())["files"] == [
        dict(file="a.sv", rows=[[3, "01", None, None, None], [5, "?", "Question", 1, 6],
                                [6, "?", "Question", 1, 7]])]


def test_identical_payload_cannot_determine_the_source_line(tmp_path):
    pytest.importorskip("pyslang")
    from rtlprep.raw_anchors import lex
    replies = []
    for line, col, raw in [(1, 3, b"  x"), (2, 2, b"\n x")]:
        (tmp_path/"a").write_bytes(raw)
        tokens, diag = lex(raw)
        assert not diag and tokens == {(line, col): (2, "Identifier", "x")}
        reply = read(dict(files=["a"], tokens=[["Identifier", "x", "file", [0, 2], None]]))
        rows = reply["files"][0]["rows"]
        target = dict(size=3, file="a", sha256=sha256(raw).hexdigest(),
                      rows=[[2, "x", "Identifier", line, col]])
        counts = grade_file(target, rows, tmp_path)["counts"]
        assert counts["line_absent"] == counts["column_absent"] == counts["text_exact"] == 1
        assert counts["source_gap_bytes"] == 2 and counts["complete"] == 0
        assert counts["joined_rows_exact"] == counts["byte_join_exact"] == 1
        replies.append(reply)
    assert replies[0] == replies[1]


@pytest.mark.parametrize("change", ["conflict", "overlap", "offset", "fragment", "parent",
                                    "file", "ambiguous", "unfinished", "gap"])
def test_corrupt_physical_input(change):
    obj = sample()
    p = obj["physical"]
    if change == "conflict":
        obj["tokens"][1][1] = "11??"
    elif change == "overlap":
        obj["tokens"].append(["Question", "?", "file", [0, 4], None])
    elif change == "offset":
        p[0][1] = -1
    elif change == "fragment":
        p[1][5] = "z"
    elif change == "parent":
        p[1][6][0][1] = 4
    elif change == "file":
        obj["files"].append("a.sv")
    elif change == "ambiguous":
        p[0][6].append(deepcopy(p[0][6][0]))
    elif change == "unfinished":
        p.pop()
    else:
        p[1][6] = []
    with pytest.raises(ValueError):
        read(obj)


def test_reference_does_not_promote_wrong_or_extra_rows(tmp_path):
    pytest.importorskip("pyslang")
    raw = b"x  y"
    (tmp_path/"a").write_bytes(raw)
    expected = dict(file="a", size=4, sha256=sha256(raw).hexdigest(),
                    rows=[[0, "x", "Identifier", 1, 1], [3, "y", "Identifier", 1, 4]])
    bad = [[0, "z", "Identifier", 1, 1], [2, " ", None, None, None]]
    result = grade_file(expected, bad, tmp_path)
    assert result["extra"] == [2] and result["mismatches"] == [[0, "text", "x", "z"]]
    counts = result["counts"]
    assert counts["text_absent"] == counts["wrong_bytes"] == 1
    assert counts["joined_rows_exact"] == counts["byte_join_exact"] == 0
    with pytest.raises(ValueError, match="duplicate"):
        grade_file(expected, bad+bad, tmp_path)


def test_foreign_view_refused_before_execution(tmp_path):
    (tmp_path/"566.json").write_text("{}")
    with pytest.raises(ValueError, match="foreign"):
        pinned(tmp_path, "cv32e40p", 566)
