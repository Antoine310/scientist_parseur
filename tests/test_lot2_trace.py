from copy import deepcopy
from hashlib import sha256
import json
import sqlite3

import pytest

from scripts.h14_unfiltered import SCOPE
from scripts.lot2_trace import check_message, load_report, match_ports, population, relations

OWNER = next(iter(SCOPE))


def inputs():
    point = [0, 7, 4]
    sites = [["assignment", role, point] for role in ("body", "body", "actual")]
    census = dict(files=["core/issue_stage.sv"],
                  instances={o: dict(sites=sites if o == OWNER else []) for o in SCOPE})
    row = dict(instance=OWNER, family="assignment")
    delivery = dict(items=[dict(row, slot=0, status="physical", span=[point, point]),
                           dict(row, slot=1, status="refused", reason="compound"),
                           dict(row, slot=2, status="refused", reason="no_syntax")])
    refusals = dict(items=[dict(instance=OWNER, slot=1, role="body", reason="compound",
                                status="body_residual"),
                           dict(instance=OWNER, slot=2, role="actual", reason="no_syntax",
                                status="output_adapter")])
    lexical = dict(items=[dict(instance=OWNER, slot=1, previous="compound", status="exact")])
    return census, delivery, refusals, lexical


def test_same_coordinate_not_same_identity_or_status():
    sites, writes, refusals, lexical = population(*inputs())
    assert len(sites) == len(writes) == 3
    assert len(refusals) == 2 and lexical.keys() == {(OWNER, 1)}
    assert writes[OWNER, 1]["status"] == "refused"


@pytest.mark.parametrize("change", ["drop", "duplicate", "role", "reason", "history", "location"])
def test_population_drift(change):
    c, d, r, w = inputs()
    if change == "drop":
        d["items"].pop()
    if change == "duplicate":
        d["items"][2] = d["items"][1]
    if change == "role":
        r["items"][1]["role"] = "body"
    if change == "reason":
        d["items"][1]["reason"] = "no_syntax"
    if change == "history":
        w["items"][0]["previous"] = "unknown"
    if change == "location":
        d["items"][0]["span"] = [[0, 7, 2], [0, 7, 4]]
    with pytest.raises(ValueError):
        population(c, d, r, w)


def crossing():
    link = dict(instance="child", slot=8, parent=OWNER, status="paired", direction="Out",
                source=["child", 4], sink=[OWNER, 4], writers=[9], readers=[5])
    row = dict(link, producer_symbol=link["source"], consumer_symbol=link["sink"],
               writers=[["child", 9]], readers=[[OWNER, 5]])
    return {("child", 8): link}, dict(items=[row])


def test_endpoint_identity_and_polarity():
    links, context = crossing()
    obs = {(OWNER, 5): dict(reads=[4], target=None),
           (OWNER, 6): dict(reads=[], target=4),
           ("other", 5): dict(reads=[4], target=4)}
    actual, external = relations(context, context, links, obs)
    assert actual == {(OWNER, 5): [(("child", 8), "readers")]}
    assert external == {("child", 9)}
    assert match_ports({("child", 9): dict(reads=[], target=4)}, links)["child", 9] == [
        (("child", 8), "writers")]
    obs[OWNER, 5]["reads"] = []
    with pytest.raises(ValueError, match="endpoint"):
        relations(context, context, links, obs)


def test_port_and_reference_losses_are_errors():
    links, context = crossing()
    with pytest.raises(ValueError, match="projection"):
        relations(context, dict(items=[]), links, {})
    bad = deepcopy(context)
    bad["items"][0]["readers"] = []
    with pytest.raises(ValueError, match="references"):
        relations(bad, bad, links, {})


def test_public_digest_and_private_message_are_separate(tmp_path):
    msg = "texte figé\n"
    plan = dict(a="F", i=0, sha=sha256(msg.encode()).hexdigest())
    assert check_message(0, msg, plan, None) == plan["sha"]
    with pytest.raises(ValueError, match="message drift"):
        check_message(0, msg.strip(), plan, None)
    ledger = tmp_path / "db0F"
    ledger.mkdir()
    with sqlite3.connect(ledger / "ledger.sqlite") as db:
        db.execute("create table trials (request text)")
        db.execute("insert into trials values (?)", (json.dumps({"input": msg.strip()}),))
    with pytest.raises(ValueError, match="request drift"):
        check_message(0, msg, plan, tmp_path)


def test_census_substitution_rejected_before_elaboration(tmp_path):
    f = tmp_path / "untrusted.json"
    f.write_text('{"configuration":{},"source_fingerprint":"other"}')
    with pytest.raises(ValueError, match="census drift"):
        load_report(f, "native-census")
