from copy import deepcopy

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_spans import project, assignment
from rtlprep.native_processes import processes
from rtlprep.snapshot_conservation import compare_bytes, compare_write, inspect, link, projection


def test_byte_equality_retains_boundary_disagreement():
    raw = b"  5'b001??  5'h1C"
    split = [(2, "5"), (3, "'b"), (5, "001"), (8, "?"), (9, "?"), (12, "5'h1C")]
    grouped = [(2, "5'b001??"), (12, "5'h1C")]
    result = compare_bytes(raw, split, grouped)
    assert result["physical_only_starts"] == [3, 5, 8, 9] and not result["syntax_only_starts"]
    assert result["bytes"] == 13
    for bad in (split[:-1], split[::-1], split+split, [(2, "6")], [(0, " ")]+split,
                [(2, "5'b")]+split[1:], [(4, "b001??")]+split[5:]):
        with pytest.raises(ValueError):
            compare_bytes(raw, split, bad)


def test_same_words_wrong_operand_boundary_and_undeclared_fields():
    item = dict(instance="a", slot=1, family="assignment", status="expanded", call=[1], process=0,
                definition=[2], lhs=["x"], operator="<=", rhs=["a", "<=", "b"])
    compare_write(item, ["x"], "<=", ["a", "<=", "b"])
    wrong = dict(item, lhs=["x", "<=", "a"], rhs=["b"])
    for row in (wrong, dict(item, hidden=True), dict(item, operator="=")):
        with pytest.raises(ValueError, match="field mismatch"):
            compare_write(row, ["x"], "<=", ["a", "<=", "b"])


def test_projection_contains_ternary_but_not_outer_if():
    words = "always_comb if ( s ) y = a ? b : c ;".split()
    def read(_):
        return words, {(1, i+1): i for i in range(len(words))}
    block = dict(span=[[0, 1, 1], [0, 1, 13]], tokens_sha256=digest(words), tokens=13)
    write = dict(status="physical", span=[[0, 1, 6], [0, 1, 12]], lhs=["y"], operator="=",
                 rhs=["a", "?", "b", ":", "c"])
    result = projection(block, [write, write, {"status": "refused"}], read)
    assert result["in_writes"] == 7 and result["control"] == {"if": 1, "?": 1}
    assert result["in_writes_control"] == {"?": 1}
    with pytest.raises(ValueError, match="foreign write"):
        projection(block, [dict(write, lhs=["z"])], read)


def test_wrong_owner_and_silent_omission(tmp_path):
    pytest.importorskip("pyslang")
    path = tmp_path/"two.sv"
    path.write_text("""module two(input logic a,b,output logic x,y);
always_comb x=a;
always_comb y=b;
endmodule
""")
    design = Design(tmp_path/"design.json", "two", (path,), (), ())
    ref = census(design, tmp_path)
    writes = project(design, tmp_path, ref, ("assignment",), assignment, "test")
    rows = [dict(instance="two", family="assignment", slot=r["slot"], status="physical",
                 span=r["span"], lhs=[x], operator="=", rhs=[y])
            for r, x, y in zip(writes["items"]["two"], "xy", "ab", strict=True)]
    views = dict(delivery={"items": rows}, writes=writes, bodies={"items": {}},
                 processes=processes(design, tmp_path, ref))
    good = inspect(design, tmp_path, ref, views)
    assert len(good["kinds"]) == 2
    with pytest.raises(ValueError, match="process partition"):
        link(good, {}, ref)
    for fault in ("owner", "slot", "duplicate", "omission", "refusal", "rhs"):
        bad = deepcopy(views)
        items = bad["delivery"]["items"]
        if fault == "owner":
            a, b = bad["processes"]["relations"]["two"]
            a[1], b[1] = b[1], a[1]
        elif fault == "slot":
            items[0]["slot"], items[1]["slot"] = items[1]["slot"], items[0]["slot"]
        elif fault == "duplicate":
            items.append(items[0])
        elif fault == "omission":
            items.pop()
        elif fault == "refusal":
            items[0].update(status="refused", reason="compound")
        else:
            items[0]["rhs"] = ["b"]
        with pytest.raises(ValueError):
            inspect(design, tmp_path, ref, bad)
