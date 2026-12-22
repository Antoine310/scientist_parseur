from copy import deepcopy
import json
import shutil
import sys

import pytest

from rtlprep.behavior_summary import summarize
from rtlprep.parameter_flow import parameter_flow
from scripts.audit_o8_access import call
from scripts.check_o8_parameters import profiles

pytestmark = pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")


@pytest.fixture(scope="module")
def view():
    return parameter_flow(list(profiles())[-1][-1], expected_top="lanes")


def test_summary(view):
    a = summarize(view, "lanes.a.q")
    assert a["status"] == "local_paths" and a["matching_items"] == 1
    assert "NegEdge lanes.a.clk" in a["text"] and "W1 then W2 | last W2" in a["text"]
    assert a["text"].count("no local write") == 1
    assert "1110" in a["text"] and "0011" not in a["text"]
    assert "0011" in summarize(view, "lanes.b.q")["text"]
    assert summarize(view, "q")["status"] == "not_in_view"


@pytest.mark.parametrize("reason", ["incomplete_inventory", "unproven_identity", "multiple_writers",
                                    "unsupported_guard", "multiple_events", "missing_location",
                                    "unresolved", "summary_limit"])
def test_no_partial_success(view, reason):
    copy = deepcopy(view)
    item = copy["items"][0]
    if reason == "incomplete_inventory":
        copy["counts"]["truncated"] = True
    elif reason == "unproven_identity":
        copy["identity_policy"] = "legacy_addressless_unique_name"
    elif reason == "multiple_writers":
        copy["items"].append(item)
    elif reason == "multiple_events":
        item["events"].append(item["events"][0])
    elif reason == "unsupported_guard":
        item["paths"][0]["guards"][0]["condition"]["kind"] = "binary"
    elif reason == "missing_location":
        item["source"] = None
    elif reason == "summary_limit":
        item["source"]["file"] = "a"*65536
    else:
        item["paths"][0]["writes_in_execution_order"][0]["rhs"] = dict(kind="unknown", reason=reason)
    report = summarize(copy, "lanes.a.q")
    assert report.get("reason", report["status"]) == reason and "text" not in report


def test_reject_reordered_priority(view):
    copy = deepcopy(view)
    copy["items"][0]["paths"][0]["writes_in_execution_order"].reverse()
    with pytest.raises(ValueError, match="write drift"):
        summarize(copy, "lanes.a.q")


def test_cli(tmp_path):
    key, top, _, ast = next(profiles())
    source = tmp_path/"elaborated_ast.json"
    source.write_text(json.dumps(ast))
    target = "audit_top.b.cell_i.q"
    result = call(sys.executable, "-m", "rtlprep.behavior_summary", source, "--top", top, "--target", target)
    assert json.loads(result.stdout) == summarize(parameter_flow(ast, expected_top=top), target)
