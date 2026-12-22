from copy import deepcopy

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.field_gaps import catalogue, VIEWS
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.raw_anchors import lex
from rtlprep.sv_perimeter import survey
from scripts.h21_reference import recount
from scripts.h22_inputs import read
from scripts.h22_reference import reference


def sample():
    sites = [["process", "body", None], ["assignment", "body", None],
             ["assignment", "body", None], ["member_access", "body", None]]
    groups = {"u": {"sites": sites}}
    ids = dict(configuration_id=digest({}), population_sha256=digest(groups))
    views = {name: dict(**ids, items=[]) for name in VIEWS}
    views["census"] = dict(**ids, instances=groups, total=4, configuration={},
                           families=dict(assignment=2, process=1, member_access=1))
    views["delivery"]["items"] = [
        dict(instance="u", slot=1, family="assignment", status="physical",
             span=[[0, 1, 5], [0, 1, 7]], lhs=["y"], operator="=", rhs=["d"]),
        dict(instance="u", slot=2, family="assignment", status="refused", reason="compound"),
        dict(instance="u", slot=3, family="member_access", status="field", name="d",
             use=[0, 1, 4], declaration=[0, 1, 2])]
    views["written"]["items"] = [dict(instance="u", slot=2, status="exact", previous="compound")]
    views["adapters"]["items"] = [dict(instance="u", slot=2, status="body_residual")]
    views["processes"].update(relations={"u": [[1, 0], [2, 0]]},
                              items={"u": [dict(slot=0, status="matched", edge=None)]})
    rows = [["u", i, *site, "old", "unique", "none"] for i, site in enumerate(sites)]
    inventory = dict(**ids, rows=rows, rows_sha256=digest(rows))
    proc = dict(instance="u", slot=0, kind="AlwaysComb", writes=[1, 2], at=[0, 1, 1])
    snap = dict(**ids, delivery_sha256=digest(views["delivery"]), processes=[proc])
    answers = dict(**ids, snapshot_sha256=digest(snap), blocks=[["u", 0, "AlwaysComb", "incomplete"]],
                   rows=[["u", 1, "partial", "statement_Break"], ["u", 2, "refused", "compound"]])
    return views, inventory, snap, answers


def test_separate_fields_from_delivery_and_control():
    v, a, s, t = sample()
    result = catalogue(v, a, s, t)
    assert result["missing"] == reference(v, s, t)["missing"] == [
        ["u", 0, 1, "partial", "statement_Break", "physical"],
        ["u", 0, 2, "refused", "compound", "exact"]]
    assert result["rows"]["u"][2][7:10] == ["refused", 0, "refused"]
    assert any(p["nulls"] == ["edge"] and "edge" not in p["present"] for p in result["profiles"])


@pytest.mark.parametrize("change", ["duplicate", "omission", "order", "configuration", "promote",
                                    "owner", "field", "member", "previous", "result", "orphan"])
def test_negative_reconciliation(change):
    v, a, s, t = sample()
    rows = v["delivery"]["items"]
    if change == "duplicate":
        rows.append(deepcopy(rows[0]))
    elif change == "omission":
        v["written"]["items"].clear()
    elif change == "order":
        a["rows"][2], a["rows"][1] = a["rows"][1], a["rows"][2]
        a["rows_sha256"] = digest(a["rows"])
    elif change == "configuration":
        v["ports"]["configuration_id"] = "alien"
    elif change == "promote":
        t["rows"][1][2] = "guarded"
    elif change == "owner":
        v["processes"]["relations"]["u"][1][1] = None
    elif change == "field":
        del rows[0]["rhs"]
    elif change == "member":
        del rows[-1]["declaration"]
    elif change == "previous":
        v["written"]["items"][0]["previous"] = "not_compound"
    elif change == "result":
        t["blocks"][0][-1] = "all_paths"
    else:
        s["processes"][0]["writes"].pop()
    s["delivery_sha256"] = digest(v["delivery"])
    t["snapshot_sha256"] = digest(s)
    with pytest.raises(ValueError):
        catalogue(v, a, s, t)


def test_wrong_h21_bytes(tmp_path):
    (tmp_path/"561.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="foreign H21"):
        read(tmp_path, "cv32e40p", tmp_path)


def test_inactive_generate_is_parsed_but_outside_current_elaboration(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path/"top.sv"
    src.write_text("""module top(input logic a, output logic y);
    if (0) begin : off
        always_comb begin assert(a); y = 0; end
    end else begin : on_block
        always_comb begin if (a) y = 1; else y = 0; end
    end
endmodule
""")
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    ref = census(design, tmp_path)
    kinds = recount(design, tmp_path, ref)["outside_family"]
    stream, _ = lex(src.read_bytes())
    count = len(stream)
    rec = dict(name="top.sv", mask="0"*count, tokens=count, mask_sha256=digest([0]*count))
    prior = dict(files=[rec], outside_family=kinds)
    data = survey(design, tmp_path, ref, prior)
    assert "ImmediateAssertion" not in kinds
    pos = next(i for i, item in enumerate(stream.values()) if item[2] == "assert")
    assert data["files"][0]["syntax_starts"][pos] == "1"
    assert len(data["outside"]["top"]) == sum(kinds.values())
    rec["mask"] = "1"*count
    with pytest.raises(ValueError, match="physical mask"):
        survey(design, tmp_path, ref, prior)
