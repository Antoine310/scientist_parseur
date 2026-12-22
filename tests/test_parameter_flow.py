from copy import deepcopy
import shutil

import pytest

from rtlprep.parameter_flow import parameter_flow
from scripts.check_o8_decisions import verify
from scripts.check_o8_parameters import profiles

pytestmark = pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")


def nodes(item, kind):
    if isinstance(item, dict):
        if item.get("kind") == kind:
            yield item
        for child in item.values():
            yield from nodes(child, kind)
    elif isinstance(item, list):
        for child in item:
            yield from nodes(child, kind)


@pytest.fixture(scope="module")
def lanes():
    return list(profiles())[-1][-1]


def test_three_profiles():
    for key, top, _, ast in profiles():
        verify(key, top, ast)


@pytest.mark.parametrize("change", ["cross", "width", "sign", "unknown", "cast", "constant",
                                    "operation", "compound", "timing", "symbol", "source"])
def test_negative_limited_to_one_site(lanes, change):
    ast = deepcopy(lanes)
    assign = next(nodes(ast, "Assignment"))
    expr = assign["right"]
    cast = expr["right"]
    ref = cast["operand"]
    if change == "cross":
        ref["symbol"] = next(r["symbol"] for r in nodes(ast, "NamedValue")
                             if r["symbol"].endswith(" MASK") and r["symbol"] != ref["symbol"])
    elif change == "width":
        cast["type"] = "logic[4:0]"
    elif change == "sign":
        ref["type"] = "logic[3:0]"
    elif change == "unknown":
        ref["constant"] = "4'sbx"
    elif change == "cast":
        cast["constant"] = "4'b0000"
    elif change == "constant":
        del ref["constant"]
    elif change == "operation":
        expr["op"] = "Add"
    elif change == "compound":
        assign["op"] = "Add"
    elif change == "timing":
        assign["timing"] = {}
    elif change == "source":
        del ref["source_column_start"]
    else:
        ref["symbol"] = "0 MASK"
    result = parameter_flow(ast, expected_top="lanes")
    statuses = {(i["target"], w["source"]["line"]): w["rhs"]["kind"]
                for i in result["items"] for p in i["paths"] for w in p["writes_in_execution_order"]}
    assert statuses.pop(("lanes.a.q", 4)) == "unknown"
    assert len(statuses) == 3 and set(statuses.values()) == {"parameter_bitwise"}


def test_extra_event_condition(lanes):
    ast = deepcopy(lanes)
    next(nodes(ast, "SignalEvent"))["iff"] = {"kind": "NamedValue"}
    first, second = parameter_flow(ast, expected_top="lanes")["items"]
    assert first["coverage"] == "partial" and first["reason"] == "qualified_event_modifier"
    assert second["coverage"] == "syntactic_paths_supported"
