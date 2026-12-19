from copy import deepcopy
import json

import pytest

from rtlprep.comb_snapshot import build, lookup
from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.raw_anchors import lex
from scripts.h23_comb import compare_block, evidence, partition
from scripts.h23_oracle import witness


def elaborate(tmp_path, body):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("module top(input logic a,b, output logic y); int i; always_comb begin\n"
                   +body+"\nend endmodule\n")
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    ref = census(design, tmp_path)
    block, = build(design, tmp_path, ref)["blocks"]
    return design, ref, block


def test_paths_include_initialization_assertion_and_conditional_break(tmp_path):
    design, ref, block = elaborate(tmp_path, """
      y = 0;
      for (i=0; i<3; i++) begin
          if (a) break;
          y |= (a && b);
          if (!b) assert(y);
      end
    """)
    assert block["status"] == "indexed"
    rows = [lookup(block, s) for s in block["slots"]]
    init = next(r for r in rows if r["lhs"] == ["i"])
    assert [s["role"] for s in init["path"]] == ["init"]
    compound = next(r for r in rows if r["operator"] == "|=")
    assert compound["rhs"] == ["(", "a", "&&", "b", ")"]
    assert compound["path"][0]["role"] == "body"
    br, check = compound["actions"]
    assert br["kind"] == "Break" and br["path"][-1]["header"] == ["if", "(", "a", ")"]
    assert check["kind"] == "ImmediateAssertion" and check["words"] == ["assert", "(", "y", ")", ";"]
    assert all(r["status"] == "syntax_only" for r in rows)
    snap = dict(processes=[dict(block, writes=block["slots"], kind="AlwaysComb")])
    oracle = witness(design, tmp_path, ref, snap)
    assert [evidence(r)[0] for r in rows] == oracle["rows"]
    assert len(oracle["actions"]) == 2
    src = tmp_path/"top.sv"
    raw = src.read_bytes()
    src.unlink()
    assert lookup(json.loads(json.dumps(block)), compound["slot"]) == compound
    proc = dict(at=block["at"], span=[block["at"], [0, *block["tokens"][-1][:2]]],
                source="matched", projection={"tokens": len(block["tokens"])})
    physical = (raw, lex(raw)[0])
    compare_block(block, proc, physical)
    bad = deepcopy(block)
    bad["tokens"][block["writes"][str(compound["slot"])]["operator"]][2] = "&="
    with pytest.raises(ValueError, match="token bytes"):
        compare_block(bad, proc, physical)
    bad = deepcopy(block)
    bad["actions"].pop()
    assert evidence(lookup(bad, compound["slot"]))[1] != evidence(compound)[1]


def test_label_order_else_and_unknown_key(tmp_path):
    _, _, block = elaborate(tmp_path, """
        case({a,b})
          0,1: y=0;
          default: if(a) y=b; else y=1;
          2: y=a;
        endcase
    """)
    rows = [lookup(block, s) for s in block["slots"]]
    row = next(r for r in rows if r["rhs"] == ["1"])
    assert [step["role"] for step in row["path"]] == ["label1", "else"]
    assert row["path"][0]["labels"] == [["0", ",", "1", ":"], ["default", ":"], ["2", ":"]]
    changed = deepcopy(row)
    changed["path"][1]["role"] = "then"
    assert evidence(changed) != evidence(row)
    with pytest.raises(ValueError, match="unknown assignment"):
        lookup(block, -1)
    block["writes"][str(row["slot"])]["path"][0][1] = "label3"
    with pytest.raises(ValueError, match="invalid alternative"):
        lookup(block, row["slot"])


@pytest.mark.parametrize("body", [
    "y = a; while(b) y = 0;",
    "y = a; assert (a) else y = b;",
    "y = a; repeat (2) y = b;",
    "`define V a\ny = `V;",
])
def test_unsupported_statement_or_origin_keeps_refusal(tmp_path, body):
    _, _, block = elaborate(tmp_path, body)
    assert block["status"] == "refused" and "writes" not in block
    assert block["slots"] and all(lookup(block, s)["status"] == "refused" for s in block["slots"])


def test_same_size_substitution_and_regression():
    keys = {("u", 1), ("u", 2)}
    prior = dict(missing=[["u", 0, 2]], keys_sha256=digest(sorted(keys)),
                 old_sha256=digest([["u", 1]]))
    assert partition(prior, keys, keys)["delta"] == [["u", 2]]
    for recovered in ({("u", 2)}, {("u", 2), ("v", 1)}, keys | {("u", 3)}):
        with pytest.raises(ValueError):
            partition(prior, keys, recovered)
