from copy import deepcopy
from dataclasses import replace

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.raw_anchors import lex
from rtlprep.raw_origins import collect, summary
from rtlprep.sv_perimeter import physical_map
from rtlprep.syntax_map import build
from scripts.h23_macro_visits import indirect
from scripts.h23_physical import verify
from scripts.h23_physical_oracle import witness


SOURCE = """`define BOTH(X,Y) ((X) && (Y))
module top(input logic a, b, output logic y);
  // Décalages en octets, même après un accent.
  `ifdef OMITTED
    wire unused = a;
  `endif
  assign y = `BOTH(a,b) && (4'b10xz === 4'b10xz);
endmodule
"""


@pytest.fixture
def sample(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path/"top.sv"
    src.write_text(SOURCE)
    d = Design(tmp_path/"design.json", "top", (src,), (), ())
    s = build(d, tmp_path)
    ref = s["census"]
    stream, diag = lex(src.read_bytes())
    assert not diag
    n = len(stream)
    h = dict(configuration_id=s["configuration_id"], population_sha256=s["population_sha256"],
             files=[dict(name="top.sv", mask="0"*n, mask_sha256=digest([0]*n), tokens=n)])
    # This fixture needs just the physical mask, with every raw token eligible.
    offsets = {addr[1] for _, _, kind, addr, _ in s["tokens"] if kind == "file"}
    gaps = dict(configuration_id=s["configuration_id"], population_sha256=s["population_sha256"],
                files=physical_map(tmp_path, ref, h, {0: offsets}))
    rows = witness(d, tmp_path, ref, h)
    directives = indirect(d, tmp_path, ref["files"])
    result = collect(d, tmp_path, h, gaps, s)
    verify(result, digest(rows), digest(directives))
    return d, h, gaps, s, result


def test_disjoint_positions_with_overlapping_evidence(sample):
    result = sample[-1]
    rows = result["rows"]
    assert rows and len({(i, p) for i, p, *_ in rows}) == len(rows)
    assert all(SOURCE.encode().startswith(r[5].encode(), r[1]) for r in rows)
    inactive, = [r for r in rows if r[5] == "unused"]
    assert inactive[9][0][0] == "IfDefDirective" and not any(inactive[6:9])
    assert any(r[7] and r[9] for r in rows)
    assert any(r[8] and r[9] for r in rows)
    assert any(r[6] and not r[9] for r in rows)
    assert result["counts"]["contained"] == len(rows)


def test_unknown_and_partial_overlap_stay_separate():
    rows = [[0, 3, 1, 4, "Identifier", "abc", [], False, False, []],
            [0, 7, 1, 8, "Identifier", "def", [], False, False, [["MacroUsage", 4, 8]]]]
    counts = summary(rows)
    assert counts["no_witness"] == counts["directive"] == 1
    assert counts["contained"] == 0


@pytest.mark.parametrize("change", ["offset", "text", "status", "directive", "omit", "duplicate",
                                    "indirect", "totals"])
def test_witness_detects_mutation(sample, change):
    result = sample[-1]
    copy = deepcopy(result)
    rows = copy["rows"]
    if change == "offset":
        rows[0][1] += 1
    elif change == "text":
        rows[0][5] += "x"
    elif change == "status":
        rows[0][7] = not rows[0][7]
    elif change == "directive":
        next(r for r in rows if r[9])[9][0][2] += 1
    elif change == "omit":
        rows.pop()
    elif change == "duplicate":
        rows.append(rows[0])
    elif change == "indirect":
        copy["indirect_directives"].append(["EndIfDirective", None, None])
    else:
        copy["counts"]["contained"] += 1
    with pytest.raises(ValueError):
        verify(copy, digest(result["rows"]), digest(result["indirect_directives"]))


@pytest.mark.parametrize("change", ["source", "mask", "flag", "configuration", "defines"])
def test_refuse_crossed_inputs(sample, tmp_path, change):
    d, h, gaps, s, _ = sample
    if change == "source":
        (tmp_path/"top.sv").write_text(SOURCE+"\n")
    elif change == "defines":
        d = replace(d, defines=("OMITTED",))
    elif change == "mask":
        h["files"][0]["mask"] = "1" + h["files"][0]["mask"][1:]
    elif change == "flag":
        f = gaps["files"][0]
        f["syntax_starts"] = f["syntax_starts"].replace("0", "1", 1)
    else:
        h["configuration_id"] = "other"
    with pytest.raises(ValueError):
        collect(d, tmp_path, h, gaps, s)
