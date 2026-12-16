import re

import pytest

from scripts.check_rq3_agent_packets import validate_facts
from scripts.rq3_agent_packets import envelopes, projection
from scripts.rtlprep_pilot import design


def fixture(clear_last):
    src = design(4, clear_last)
    lines = src.splitlines()
    declarations = []
    for n, names in enumerate(("clk reset load clear invert", "d q", "chosen step result"), 1):
        for name in names.split():
            pos = re.search(r"\b" + name + r"\b", lines[n-1]).start()
            declarations.append(dict(name=name, declaration=[0, n, pos+1]))
    sites = []
    for n in (4, 5, 6, 8, 10, 11):
        line = lines[n-1]
        match = re.search(r"(\w+) (<=|=) (.+);", line)
        lhs, op, rhs = match.groups()
        tokens = {4: ["invert", "?", "~", "d", ":", "d"], 5: ["chosen", "+", "1", "'b", "1"]}
        parts = tokens.get(n, [rhs])
        sites.append(dict(instance="pilot", family="assignment", status="physical", slot=n+50,
                          lhs=[lhs], operator=op, rhs=parts,
                          span=[[0, n, match.start()+1], [0, n, len(line)-len(parts[-1])]]))
    return src, dict(declarations=dict(pilot=declarations)), sites[::-1]


@pytest.mark.parametrize("clear_last", [False, True])
def test_physical_order_and_guards(clear_last):
    facts = projection(*fixture(clear_last))
    assert validate_facts(facts, 4, clear_last) == 4096
    with pytest.raises(ValueError, match="writer order|transition"):
        validate_facts(facts, 4, not clear_last)


@pytest.mark.parametrize("mutation", ["guard", "event", "span", "width", "extra", "resolution", "rhs"])
def test_fail_closed(mutation):
    src, index, sites = fixture(False)
    if mutation == "event":
        src = src.replace("posedge", "negedge")
    if mutation == "span":
        sites[0]["span"][0][2] += 1
    if mutation == "width":
        src = src.replace("[3:0]", "[7:0]")
    with pytest.raises(ValueError):
        facts = projection(src, index, sites)
        if mutation == "guard":
            del facts["nba_in_source_order"][1]["when"]["reset"]
        if mutation == "extra":
            facts["signals"]["q"]["answer"] = 0
        if mutation == "resolution":
            facts["resolution"] = "first"
        if mutation == "rhs":
            facts["nba_in_source_order"][-1]["expression"] = "'0"
        validate_facts(facts, 4, False)


def test_separate_messages():
    common = dict(instruction="prompt", question="one", rtl="raw")
    facts = projection(*fixture(True))
    calls = [{"name": "example"}]
    arms = envelopes(common, facts, calls)
    assert arms["A"] == common
    assert arms["B"] == dict(instruction="prompt", question="one", representation=facts)
    assert arms["C"] == dict(common, representation=facts)
    assert arms["D"] == dict(arms["B"], allowed_calls=calls)
    with pytest.raises(ValueError, match="fields"):
        envelopes(dict(common, answer=2), facts, calls)
