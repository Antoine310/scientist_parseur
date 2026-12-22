from copy import deepcopy
import json

import pytest

from rtlprep.comb_snapshot import build
from rtlprep.completeness_reference import digest
from rtlprep.context_delivery import Context, tool_message
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.operator_lookup import encode
from rtlprep.write_context import sections, write_view
from scripts.h23_oracle import witness
from scripts.h24_relations import grade_blocks
from scripts.h25_control_reference import check_operators
from scripts.h25_controls import INDEX, decode
from scripts.h25_prepare import prepare


def example():
    write = dict(lhs=["y"], rhs=["v"], path=[dict(role="label42", at=[0, 3, 5],
                 header=["case", "(", "opcode", ")"], labels=[[str(i), ":"] for i in range(520)])],
                 actions=[dict(kind="Break", at=[0, 8, 3], words=["break", ";"], path=[])])
    group = [17, 4, "a.sv", [1, 2], [4, 7], "=", "refused", "unsupported statement Case", 1, 1]
    return group, sections(write, 0)


def test_refusal_travels_with_every_page_and_slot(tmp_path):
    group, parts = example()
    anchor = dict(zip(INDEX, group, strict=True))
    data = dict(schema="rtlprep_context_v1", configuration_id="c"*64, population_sha256="b"*64,
                view="writes", groups={"t": [group]}, details={"t": {"17": parts}})
    p = tmp_path / "view"
    p.write_bytes(encode(data))
    c = Context(p, digest(data))
    assert json.loads(c.read("t"))["scope"] == "syntax_index_only_request_slot"
    assert json.loads(c.read("t", 18))["anchor"] is None
    cursor, rows, calls = None, [], 0
    while True:
        reply = c.read("t", 17, cursor=cursor)
        calls += 1
        page = json.loads(reply)
        assert page["anchor"] == anchor and page["scope"] == "syntax_only_requires_all_pages"
        assert len(tool_message(reply)) <= 4096
        rows.extend(page["rows"])
        cursor = page["cursor"]
        if cursor is None:
            assert page["stop"] == "end" and calls > 1
            break
        with pytest.raises(ValueError):
            c.read("t", 18, cursor=cursor)
        with pytest.raises(ValueError):
            decode("t", anchor, rows, 0)
    w, actions = decode("t", anchor, rows, 0)
    assert w[-1][0][3][42] == ["42", ":"] and actions[0][2] == "Break"


@pytest.mark.parametrize("change", ["drop", "repeat", "swap", "gap", "omit_action", "add_action"])
def test_fragments_cannot_be_accepted_as_complete(change):
    group, rows = example()
    if change == "drop":
        rows.pop(1)
    elif change == "repeat":
        rows.insert(2, rows[2])
    elif change == "swap":
        rows[2], rows[3] = rows[3], rows[2]
    elif change == "gap":
        rows[2][1]["first"] = 1
    elif change == "omit_action":
        rows.pop()
    else:
        rows.append(rows[-1])
    with pytest.raises(ValueError):
        decode("t", dict(zip(INDEX, group, strict=True)), rows, 0)


def test_operator_check_preserves_missing_and_different():
    row = example()[0]
    word = [100, "=", "Equals", 4, 7]
    check = lambda r: check_operators({"t": [row]}, {("a.sv", 4): [r]})
    assert check(word)["equal"] == 1
    assert check([100, "<=", *word[2:]])["different"]
    assert check(word[:4]+[8])["absent"]
    with pytest.raises(ValueError):
        check_operators({"t": [row]}, {("a.sv", 4): [word, word]})


def test_native_case_loop_and_action(tmp_path):
    pytest.importorskip("pyslang")
    path = tmp_path / "top.sv"
    path.write_text("""module top(input logic a, output logic y);
    int i;
    always_comb begin
        y = 0;
        for (i=0; i<3; i++) begin
            case (i)
              0: if (a) y = 1;
              default: y |= a;
            endcase
            if (a) break;
        end
    end
    endmodule
    """)
    design = Design(tmp_path/"design.json", "top", (path,), (), ())
    ref = census(design, tmp_path)
    blocks = build(design, tmp_path, ref)
    block, = blocks["blocks"]
    owner, proc = block["instance"], block["slot"]
    sites = [[*r] + [None]*10 for r in ref["instances"][owner]["sites"]]
    sites[proc][11:13] = ["refused", "test refusal"]
    for s in block["slots"]:
        sites[s][8] = proc
    cat = dict(configuration_id=ref["configuration_id"], population_sha256=ref["population_sha256"],
               files=[dict(name=path.name)], rows={owner: sites})
    view = write_view(blocks, cat)
    oracle = witness(design, tmp_path, ref, dict(processes=[
        dict(block, kind="AlwaysComb", writes=block["slots"])]))
    rows = []
    for group in view["groups"][owner]:
        row, actions = decode(owner, dict(zip(INDEX, group, strict=True)),
                              view["details"][owner][str(group[0])], 0)
        rows.append(row)
        assert group[7] == "test refusal" and actions[0][2] == "Break"
    assert grade_blocks(dict(rows=rows, actions=actions), oracle)["writes"] == len(block["slots"])
    bad = deepcopy(rows)
    bad[-1][-1][-1][1] = "then"
    with pytest.raises(ValueError):
        grade_blocks(dict(rows=bad, actions=actions), oracle)
    with pytest.raises(ValueError):
        write_view(blocks, dict(cat, population_sha256="a"*64))
    sites[proc][12] = None
    with pytest.raises(ValueError, match="compiler status"):
        write_view(blocks, cat)


def test_preparation_needs_pinned_inputs(tmp_path):
    with pytest.raises(ValueError):
        prepare("sites", "cv32e40p", tmp_path)
    (tmp_path / "565.json").write_text("{}")
    with pytest.raises(ValueError, match="foreign"):
        prepare("writes", "cv32e40p", tmp_path)
