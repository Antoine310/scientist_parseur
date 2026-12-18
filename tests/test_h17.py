import json

import pytest

from scripts.h17_audit import BASE, reconcile, witnesses
from scripts.h17_scopes import QUESTIONS, project


def sample():
    port = dict(parent="cva6", signal="cva6.x", status="paired")
    links = [dict(port, source=[0, 3, 5], instance="cva6.controller_i", direction="Out",
                  consumer_symbol=["cva6", 12], writers=[["cva6.controller_i", 4]], port="a"),
             dict(port, source=[0, 4, 6], instance="cva6.other", direction="In",
                  producer_symbol=["cva6", 12], port="b"),
             dict(parent="cva6", source=[0, 5, 5], status="excluded", refusal="unsupported")]
    facts = {owner: {str(i): dict(instance=owner, span=[[k, 2, 1], [k, 2, 3]],
                                 slot=i, status="physical", lhs=["a"])}
             for k, (owner, i) in enumerate([("cva6", 3), ("cva6.controller_i", 4)])}
    return dict(schema="test", configuration_id="demo", items=links, facts=facts,
                files=["core/cva6.sv", "core/controller.sv"], decisions={})


def test_reconcile_unrelated_refusal():
    report = sample()
    doc = project(report, report["files"])
    reconcile(report, report["files"], doc)
    doc["items"].pop()
    with pytest.raises(ValueError, match="physical ports"):
        reconcile(report, report["files"], doc)


def test_wrong_owner_and_unlocated():
    report = sample()
    report["items"][0]["source"] = None
    with pytest.raises(ValueError, match="unlocated"):
        project(report, report["files"])
    report = sample()
    report["facts"]["another"] = report["facts"]["cva6"]
    with pytest.raises(ValueError, match="unmapped"):
        project(report, report["files"])


def test_wrong_writer_and_wrong_symbol():
    report = sample()
    doc = project(report, report["files"])
    key = dict(ports=["a", "b"], citations=["core/cva6.sv:3", "core/cva6.sv:4",
                                           "core/controller.sv:7"])
    assert witnesses(doc, "x", "other", key) == [True, True, False]
    doc["items"][1]["producer_symbol"][1] = 100
    with pytest.raises(ValueError, match="symbol mismatch"):
        witnesses(doc, "x", "other", key)


def test_frozen_scopes():
    rows = json.loads((BASE/"plan.json").read_bytes())["rows"]
    ref = [r for r in json.loads(QUESTIONS.with_name("plan.json").read_bytes()) if r["a"] == "A"]
    assert len(rows) == 36
    for i, old in enumerate(ref):
        a, b, u = rows[3*i:3*i+3]
        assert [r["scope"] for r in (a, b, u)] == ["original", "receiver", "union"]
        assert (a["i"], b["i"], u["i"]) == (i, i, i)
        assert (a["raw_sha"], a["raw"]) == (old["sha"], old["n"])
        assert set(a["files"]) < set(b["files"]) < set(u["files"])
        assert len(b["files"]) == len(a["files"])+1
    assert len({r["context_sha"] for r in rows[2::3]}) == 1
    for group, raw, tables, smaller in [(rows[::3], 556825, 399442, 11),
                                        (rows[1::3], 643116, 490964, 8),
                                        (rows[2::3], 1492093, 1000321, 12)]:
        assert sum(r["raw"] for r in group) == raw
        assert sum(r["table"] for r in group) == tables
        assert sum(r["raw"] > r["table"] for r in group) == smaller
    other = [r for r in rows[1::3] if "core/csr_regfile.sv" not in r["files"]]
    assert len(other) == 8 and all(r["plain_body"] < r["table_body"] for r in other)
