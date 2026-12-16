from copy import deepcopy
import json

import pytest

from scripts.check_rq3_grammar import cases, slot_matches
from scripts.rq3_compact import digest, line_paths, numbered


def trial(key, text, reason="stop"):
    choice = dict(message=dict(content=text), finish_reason=reason)
    return dict(key=key, measurement=dict(response=dict(choices=[choice])))


def test_controlled_replacement_and_prefix():
    text = '{"value": 2, "citations": [2]}'
    checks = cases([trial("w4-1-D-C", text), trial("w4-0-D-C", "{", "length")])
    assert [r[-1] for r in checks] == ["complete", "complete", "rejected", "rejected",
                                       "rejected", "prefix"]
    assert checks[1][2] == '{"value": null, "citations": [2]}'
    with pytest.raises(ValueError, match="history"):
        cases([trial("w4-0-D-A", '{"value": 1}')])


def test_slot_match_is_ordered_and_excludes_prefix(tmp_path):
    base = tmp_path/"w4-1"/"C"
    base.mkdir(parents=True)
    (base/"index.json").write_text(json.dumps(dict(declarations=dict(pilot=[dict(slot=3)]))))
    (base/"chains.json").write_text(json.dumps(dict(items=dict(pilot=dict(paths={"4": [[9, 3, 4]]})))))
    trials = [trial(f"w4-1-{q}-C", json.dumps(dict(citations=c)))
              for q, c in zip("ABC", [[9, 3, 4], [4, 3, 9], [3]])]
    trials.append(trial("w4-1-D-C", "{", "length"))
    assert slot_matches(trials, tmp_path) == dict(C_scored=3, C_declaration_slots=1, C_path_slots=1)


def test_numbering_preserves_blank_lines_and_final_newline():
    assert numbered("a\n\n b\n") == "L1 a\nL2 \nL3  b\n"
    assert numbered("a") == "L1 a"


@pytest.fixture
def example():
    source = "a=b;\n\nc=a;\nd=c;\n"
    meta = dict(files=["pilot.sv"], checksums={"pilot.sv": digest(source.encode())},
                configuration_id="test")
    items = [dict(slot=k, span=[[0, n, 1], [0, n, 3]], status="physical", family="assignment",
                  lhs=[lhs], operator="=", rhs=[rhs], instance="pilot")
             for k, n, lhs, rhs in [(11, 1, "a", "b"), (7, 3, "c", "a"), (20, 4, "d", "c")]]
    group = dict(writes={str(i["slot"]): deepcopy(i) for i in items}, paths={"20": [[11, 7, 20]]})
    return source, dict(meta, items=items), dict(meta, items=dict(pilot=group))


def test_nonconsecutive_lines_and_slots(example):
    assert line_paths(*example) == [["L1", "L3", "L4"]]


@pytest.mark.parametrize("error", ["source", "config", "text", "slot", "missing", "write"])
def test_refuse_drift(example, error):
    src, delivery, chains = example
    group = chains["items"]["pilot"]
    if error == "source":
        src += "\n"
    elif error == "config":
        delivery["configuration_id"] = "other"
    elif error == "text":
        delivery["items"][0]["rhs"] = group["writes"]["11"]["rhs"] = ["z"]
    elif error == "slot":
        delivery["items"].append(delivery["items"][0])
    elif error == "missing":
        group["paths"]["20"][0][0] = 999
    else:
        group["writes"]["11"]["operator"] = "<="
    with pytest.raises(ValueError):
        line_paths(src, delivery, chains)
