from copy import deepcopy
import json

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.context_delivery import Context, text_view, tool_message
from rtlprep.operator_lookup import encode


def fixture():
    files = ["a.sv", "b.sv"]
    tokens = [[0, "wire", "WireKeyword", 1, 1], [5, "a", "Identifier", 1, 6],
              [8, "a", "Identifier", 3, 1]]
    data = dict(files=[dict(file=f, rows=deepcopy(tokens)) for f in files])
    extra = dict(configuration_id="c"*64, population_sha256="b"*64, files=files,
                 rows=[[0, 5, 1, 6, "Identifier", "a", [], True, False, [["MacroUsage", 5, 6]]]])
    return data, extra


def test_same_word_or_line_is_not_an_identity(tmp_path):
    data, extra = fixture()
    view = text_view(data, extra)
    path = tmp_path / "view"
    path.write_bytes(encode(view))
    c = Context(path, digest(view))
    a = json.loads(c.read("a.sv", 1))
    b = json.loads(c.read("b.sv", 1))
    assert a["scope"] == b["scope"] == "physical_tokens_only_activity_unknown"
    assert a["rows"] == [data["files"][0]["rows"][0] + [None],
                          data["files"][0]["rows"][1] + [extra["rows"][0][6:]]]
    assert b["rows"][1][-1] is None
    assert not json.loads(c.read("a.sv", 2))["rows"]
    assert json.loads(c.read("a.sv", 3))["rows"][0][0] == 8
    for args in (dict(negatives=True), dict(key=0), dict(key=-1)):
        with pytest.raises(ValueError):
            c.read("a.sv", **args)


@pytest.mark.parametrize("change", ["order", "line", "duplicate", "origin", "word", "location"])
def test_foreign_token_evidence(change, tmp_path):
    data, extra = fixture()
    if change == "order":
        data["files"].reverse()
    elif change == "line":
        data["files"][0]["rows"][-1][3] = 0
    elif change == "duplicate":
        extra["rows"] *= 2
    elif change == "origin":
        extra["rows"][0][1] = 4
    elif change == "word":
        extra["rows"][0][5] = "b"
    else:
        extra["rows"][0][3] += 1
    with pytest.raises(ValueError):
        view = text_view(data, extra)
        p = tmp_path / "view"
        p.write_bytes(encode(view))
        Context(p, digest(view))


def test_long_line_no_implicit_truncation(tmp_path):
    data, extra = fixture()
    data["files"][1]["rows"] = [[i, "(", "OpenParenthesis", 1, i+1] for i in range(120)]
    view = text_view(data, extra)
    p = tmp_path / "view"
    p.write_bytes(encode(view))
    c = Context(p, digest(view))
    rows, cursor = [], None
    while True:
        reply = c.read("b.sv", 1, cursor=cursor)
        assert len(tool_message(reply)) <= 4096
        page = json.loads(reply)
        assert page["start"] == len(rows) and page["total"] == 120
        rows.extend(page["rows"])
        cursor = page["cursor"]
        if cursor is None:
            assert page["stop"] == "end" and page["start"] > 0
            break
        with pytest.raises(ValueError):
            c.read("b.sv", cursor=cursor)
    assert rows == view["groups"]["b.sv"]
