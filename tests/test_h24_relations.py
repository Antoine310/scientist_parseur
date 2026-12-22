from copy import deepcopy
import ctypes.util
import sys

import pytest

from rtlprep.completeness_reference import digest
from scripts.h24_isolation import isolated
from scripts.h24_relation_reader import read
from scripts.h24_relations import grade_blocks, grade_context, grade_records


def example():
    return dict(instance="a", slot=1, file=0, status="indexed", slots=[8], at=[0, 1, 1],
                tokens=[[1, i+1, word] for i, word in enumerate(
                    ["always_comb", "case", "(", "s", ")", "1", ":", "default", ":",
                     "2", ",", "3", ":", "x", "|=", "b", "break"])],
                frames=[dict(kind="CaseStatement", header=[1, 5], labels=[[5, 7], [7, 9], [9, 13]])],
                writes={"8": dict(start=13, operator=14, stop=16, path=[[0, "label2"]])},
                actions=[dict(kind="Break", span=[16, 17], path=[[0, "label1"]])])


def expected_block():
    phrase = digest([["case", "(", "s", ")"], [["1", ":"], ["default", ":"], ["2", ",", "3", ":"]]])
    return dict(rows=[["a", 8, 1, [0, 1, 15], ["x"], "|=", ["b"], [[[0, 1, 2], "label2", phrase]]]],
                actions=[["a", 1, "Break", [0, 1, 17], ["break"], [[[0, 1, 2], "label1", phrase]]]])


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="Linux libseccomp required")
def test_separate_interpreter_reads_case_order_and_separate_actions():
    answer = isolated("relation", dict(query="blocks", blocks=[example()]))
    result = grade_blocks(answer, expected_block())
    assert result["steps"] == {"label2": 1}
    assert result["actions"] == {"Break": 1}


@pytest.mark.parametrize("change", ["swap", "break", "unknown", "lhs", "owner", "lost", "duplicate"])
def test_case_mutations(change):
    b = example()
    if change == "swap":
        b["frames"][0]["labels"].reverse()
    elif change == "break":
        b["actions"][0]["path"][0][1] = "label2"
    elif change == "unknown":
        b["writes"]["8"]["path"][0][1] = "label3"
    elif change == "lhs":
        b["tokens"][13][2] = "z"
    elif change == "owner":
        b["instance"] = "b"
    elif change == "lost":
        b["actions"].clear()
    else:
        b["slots"].append(8)
    with pytest.raises(ValueError):
        grade_blocks(read(dict(query="blocks", blocks=[b])), expected_block())


def shared():
    req = dict(query="context", tokens=[["Identifier", "x", "macro", [0, 5], [1, 9]]],
               nodes=[["ModuleDeclaration", None, 0, 1], ["DataDeclaration", 0, 0, 1],
                      ["IdentifierName", 1, 0, 1], ["IdentifierName", 0, 0, 1]],
               links={}, outside={}, instances={}, names={}, implicit={})
    for o in ("top.a", "top.b"):
        req["links"][o] = [2, -1]
        req["instances"][o] = dict(module="m", sites=[["variable", "body", [0, 2, 1]],
                                                      ["parameter", "body", None]])
        req["outside"][o] = [["NamedValue", "actual", -2]]
        req["names"][o] = {"0": ["name", "Variable", "x", o+".x"]}
    return req


def test_strict_parent_and_distinct_hierarchical_names():
    result = read(shared())
    assert result["declarations"] == {"1": ["DataDeclaration", ["x"]]}
    for o, (_, rows, other) in result["owners"].items():
        assert rows[0][3:6] == [2, "IdentifierName", 1]
        assert rows[1][3:6] == [-1, None, None]
        assert other[0][2] == -2 and other[0][-1][-1] == o+".x"
    assert result["macros"] == [[0, "Identifier", "x", [0, 5], [1, 9]]]


@pytest.mark.parametrize("change", ["scope", "macro", "missing", "instance", "loop", "orphan", "unknown"])
def test_same_text_different_context(change):
    req = shared()
    expected = deepcopy(read(req))
    if change == "scope":
        req["links"]["top.b"][0] = 3
    elif change == "macro":
        req["tokens"][0][4] = [0, 5]
    elif change == "missing":
        req["links"].pop("top.b")
    elif change == "instance":
        req["names"]["top.b"] = req["names"]["top.a"]
    elif change == "loop":
        req["nodes"][2][1] = 2
    elif change == "orphan":
        req["names"]["top.a"]["1"] = ["orphan"]
    else:
        req["links"]["top.a"][1] = -3
    with pytest.raises(ValueError):
        grade_context(read(req), expected)


def test_absent_receipt_and_refusal_are_not_equivalent():
    sites = [["conversion", "body", None], ["connection", "actual", [1, 8, 3]]]
    inv = dict(rows=[["a", i, *s, st] for i, (s, st) in enumerate(zip(
        sites, ["refused/non_integral", "unresolved/ref"]))])
    positions = {("a", 0): dict(slot=0, refusal="non_integral")}
    req = dict(query="records", instances={"a": dict(sites=sites)},
               supplement={"a": {"0": {"positions": positions["a", 0]}}})
    got = grade_records(read(req), inv, positions)
    assert got["families"]["conversion"]["negative_exact"] == 1
    assert got["families"]["connection"]["negative_absent"] == 1
    req["history"] = {"a": [sites[0]+["refused/non_integral"], sites[1]+["unresolved/ref"]]}
    req["positions"] = {"a": [positions["a", 0]]}
    actual = read(req)
    assert grade_records(actual, inv, positions)["families"]["connection"]["negative_exact"] == 1
    actual["a"][0][2:] = ["fixed", {"slot": 0, "signed_out": False}]
    assert len(grade_records(actual, inv, positions)["differences"]) == 2
    req["positions"]["a"] *= 2
    with pytest.raises(ValueError, match="repeated position"):
        read(req)


def test_wrong_sign_or_width_and_foreign_positions_are_detected():
    expected = dict(rows=[["a", 0, "conversion", "body", None, "fixed"]])
    fields = dict(slot=0, source=8, target=32, signed_in=True, signed_out=False)
    for attr in ("source", "signed_out"):
        changed = dict(fields)
        changed[attr] = 1
        grade = grade_records({"a": [[0, "conversion", "fixed", changed]]}, expected, {("a", 0): fields})
        assert grade["families"]["conversion"]["fields_different"] == 1
    with pytest.raises(ValueError, match="foreign"):
        grade_records({"b": [[0, "conversion", "fixed", fields]]}, expected, {("a", 0): fields})


@pytest.mark.parametrize("o,s", [("b", "0"), ("a", "1"), ("a", "-1"), ("a", "00")])
def test_unclaimed_supplement_is_not_silently_discarded(o, s):
    with pytest.raises(ValueError, match="receipt"):
        read(dict(query="records", instances={"a": dict(sites=[["connection", "actual", None]])},
                  supplement={o: {s: {}}}))
