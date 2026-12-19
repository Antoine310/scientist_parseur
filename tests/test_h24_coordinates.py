import ctypes.util
from hashlib import sha256
import sys

import pytest

from rtlprep.line_index import line_index, widths
from scripts.h24_coordinate_reader import raw_kind, read
from scripts.h24_isolation import isolated


def test_widths_describe_boundaries_and_not_lexical_content():
    assert widths(b"") == [0]
    assert widths(b"a\r\nb\rc\n") == [3, 2, 2, 0]
    assert widths("/*é*/ x;".encode()) == [9]
    assert widths(b"wire a;\n") == widths(b"// abc!\n") == [8, 0]


def test_index_checks_source_content(tmp_path):
    p = tmp_path/"a.sv"
    p.write_bytes(b"wire a;\n")
    spec = dict(files={"a.sv": sha256(p.read_bytes()).hexdigest()})
    index = line_index(tmp_path, spec)
    assert set(index) == {"configuration_id", "schema", "widths"} and index["widths"] == [[8, 0]]
    p.write_bytes(b"wire b;\n")
    with pytest.raises(ValueError, match="changed raw source"):
        line_index(tmp_path, spec)


@pytest.mark.parametrize("word,kind", [
    ("1_234", "IntegerLiteral"), ("?", "Question"), ("abcD02", "Identifier"),
    ("xZ", "Identifier"), ("3e4", "RealLiteral"), ("1_0E+03", "RealLiteral"),
    ("", None), ("10xx", None), ("01?", None), ("4'bx", None), ("variable", None)])
def test_fragment_classification(word, kind):
    assert raw_kind(word) == kind


def payload():
    return dict(configuration_id="c", files=["t.sv"], classify=True,
                tokens=[["IntegerLiteral", "01??", "file", [0, 3], None]],
                physical=[[0, i, 2, i-2, "Question", "?", [["IntegerLiteral", 3, 7]], False,
                           False, []] for i in [5, 6]],
                lines=dict(configuration_id="c", schema="line_widths_v1", widths=[[3, 4]]))


@pytest.mark.parametrize("mutation", ["identity", "zero", "size", "move", "owner", "boolean"])
def test_conflicting_layout_is_rejected(mutation):
    request = payload()
    index = request["lines"]
    if mutation == "identity":
        index["configuration_id"] = "other"
    else:
        index["widths"] = {"zero": [[0, 7]], "size": [[3, 3]], "move": [[2, 5]],
                           "owner": [[3, 4], [2]], "boolean": [[True, 6]]}[mutation]
    with pytest.raises(ValueError):
        read(request)


def test_same_size_wrong_line_without_anchor_must_be_detected_externally(tmp_path):
    pytest.importorskip("pyslang")
    from scripts.h24_lexical import grade_file
    request = payload()
    request.update(physical=[], tokens=[["Identifier", "x", "file", [0, 3], None]])
    request["lines"]["widths"] = [[2, 2]]
    raw = b"  \nx"
    (tmp_path/"t.sv").write_bytes(raw)
    ref = dict(file="t.sv", size=len(raw), sha256=sha256(raw).hexdigest(),
               rows=[[3, "x", "Identifier", 2, 1]])
    answer = read(request)["files"][0]["rows"]
    grade = grade_file(ref, answer, tmp_path)
    assert grade["mismatches"] == [[3, "column", 1, 2]]
    assert grade["counts"]["complete"] == 0


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="autonomous reading requires Linux and libseccomp")
def test_recover_all_fields_on_separate_example(tmp_path):
    pytest.importorskip("pyslang")
    from rtlprep.manifest import Design
    from rtlprep.raw_anchors import lex
    from rtlprep.syntax_map import build
    from scripts.h23_physical_oracle import witness
    p = tmp_path/"t.sv"
    raw = ("// élément\r\nmodule top(output logic [15:0] y);\r\n"
           "  /*é*/ assign y = 16'h1e20 ^ 16'hFEED ^ 16'b10xz;\nendmodule").encode()
    p.write_bytes(raw)
    design = Design(tmp_path/"design.json", "top", (p,), (), ())
    syntax = build(design, tmp_path)
    census = syntax["census"]
    stream, diag = lex(raw)
    assert not diag
    inv = dict(files=[dict(name=p.name, mask="0"*len(stream))])
    extra = witness(design, tmp_path, census, inv)
    request = dict(tokens=syntax["tokens"], files=[p.name], physical=extra, classify=True,
                   configuration_id=census["configuration_id"], lines=line_index(tmp_path, census["configuration"]))
    got = isolated("coordinate", request)["files"][0]["rows"]
    assert got == [[pos, word, kind, line, col] for (line, col), (pos, kind, word) in stream.items()]


def test_external_seal_rejects_repartition_even_when_file_size_is_unchanged(tmp_path, monkeypatch):
    from rtlprep.completeness_reference import digest
    from rtlprep.operator_lookup import encode
    from scripts.h24_readback import INDEX, stored_index
    row = payload()["lines"]
    monkeypatch.setitem(INDEX, "sample", digest(row))
    path = tmp_path/"lines.json"
    path.write_bytes(encode(row))
    assert stored_index(tmp_path, "sample") == row
    row["widths"] = [[2, 5]]
    path.write_bytes(encode(row))
    with pytest.raises(ValueError, match="changed line index"):
        stored_index(tmp_path, "sample")
