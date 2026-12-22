from copy import deepcopy
import json

import pytest

from scripts import h28a_results as h
from scripts.h28a_ledger import protocol
from scripts.h28a_receipts import bind, public_bytes, sha
from scripts.h28_oracle import answers


def test_partial_reason_is_separate_from_formal_answer_fields():
    key = "lsu2"
    data = dict(answers()[key], why="court")
    row = dict(case=key, text=json.dumps(data), status="response")
    opinion = dict(verdict="partial", note="trop court")
    test = h.assess(key, row, opinion)
    assert test["exact"] and not test["joint"]
    for field in ("values", "lines", "alternative"):
        v = h.assess(key, dict(row, text=json.dumps(dict(data, **{field: []}))), opinion)
        assert not v["exact"] and not v["joint"]
    for status in ("service_refusal", "budget_exceeded"):
        flags = h.assess(key, dict(row, status=status), dict(verdict="missing", note="absent"))
        assert not flags["parsed"] and not flags["joint"]
    with pytest.raises(ValueError):
        h.assess(key, row, dict(verdict="error", note=""))


def test_independent_receipt_and_request_settings(tmp_path):
    folder = tmp_path/"messages"
    folder.mkdir()
    (folder/(sha(b"t")+".txt")).write_bytes(b"t")
    tag = dict(h28_trial="x")
    common = dict(model="gpt-6.1-terra", max_output_tokens=2048, tools=[], store=False,
                  truncation="disabled", service_tier="default", reasoning=dict(effort="medium"),
                  metadata=tag)
    body = public_bytes(dict(common, input="t", background=False, stream=False, tool_choice="none",
                             prompt_cache_options=dict(mode="explicit")))
    item = dict(slot="x", input_tokens=7, request_sha256=sha(body), sha256=sha(b"t"))
    usage = dict(input_tokens=7, output_tokens=3, total_tokens=10,
                 input_tokens_details=dict(cached_tokens=0))
    response = dict(common, usage=usage)
    assert bind(tmp_path, item, body, public_bytes(response)) == dict(cost_nusd=22000, total_tokens=10)
    for extra in (dict(model="other"), dict(metadata={}), dict(service_tier="priority"),
                  dict(usage=dict(usage, total_tokens=9)),
                  dict(usage=dict(usage, input_tokens_details={"cached_tokens": 1}))):
        with pytest.raises(ValueError):
            bind(tmp_path, item, body, public_bytes(dict(response, **extra)))
    with pytest.raises(ValueError):
        bind(tmp_path, item, body+b" ", public_bytes(response))


@pytest.fixture
def public():
    plan = protocol()
    replies, opinions, costs = {}, {}, []
    for i, item in enumerate(plan["items"]):
        key = item["case"]
        pin = sha(str(i).encode())
        replies[pin] = dict(case=key, text=json.dumps(dict(answers()[key], why="test")), status="response")
        opinions[pin] = dict(verdict="ok", note="")
        n = item["input_tokens"]
        costs.append(dict(input_tokens=n, output_tokens=1, cached_tokens=0, reasoning_tokens=1,
                          cost_nusd=n*1000+5000, response_sha256=pin, slot=item["slot"],
                          elapsed_ns=9000, total_tokens=n+1))
    return plan, costs, replies, opinions


def test_pair_direction_and_totals(public):
    plan, costs, replies, opinions = public
    pin = costs[0]["response_sha256"]
    opinions[pin] = dict(verdict="error", note="test")
    grid = h.records(*public)
    summary = h.report(grid)
    assert summary["totals"]["exact"] == 136 and summary["totals"]["joint"] == 135
    assert summary["totals"]["total_tokens"] == 387460+136
    assert summary["conditional"]["joint"] == 16
    assert summary["panels"]["cpu"]["pairs"]["AB"]["joint"] == dict(
        win=[["core/cva6.sv", 1]], loss=[], tie=5)
    assert summary["panels"]["cpu"]["arms"]["A"]["twice"] == 2


@pytest.mark.parametrize("bad", ["cost_nusd", "slot", "input_tokens", "response_sha256",
                                  "total_tokens", "reasoning_tokens", "cached_tokens"])
def test_crossed_or_changed_cost(public, bad):
    plan, costs, replies, opinions = public
    data = deepcopy(costs)
    data[0][bad] = data[1][bad] if bad in ("slot", "response_sha256") else 55
    with pytest.raises(ValueError):
        h.records(plan, data, replies, opinions)


def test_no_omissions(public):
    plan, costs, replies, opinions = public
    with pytest.raises(ValueError):
        h.records(plan, costs[:-1], replies, opinions)
    opinions.pop(next(iter(opinions)))
    with pytest.raises(ValueError):
        h.records(plan, costs, replies, opinions)


def test_real_terra_paired_observations():
    # The repeated R/F fallback has identical inputs but can yield different explanations.
    grid = h.load()
    summary = h.report(grid)
    totals = summary["totals"]
    assert totals["n"] == totals["parsed"] == totals["status"]["response"] == 136
    assert (totals["exact"], totals["joint"]) == (131, 118)
    assert (totals["input_tokens"], totals["output_tokens"], totals["reasoning_tokens"],
            totals["total_tokens"], totals["cost_nusd"]) == (387460, 47311, 30126, 434771, 624015000)
    assert all(r["exact"] for r in grid.values() if r["arm"] in "AB")
    assert not grid["sram2", "Q", 1]["all_values"] and grid["sram2", "Q", 2]["all_values"]
    assert grid["wild1", "R", 1]["joint"] != grid["wild1", "F", 1]["joint"]
    assert grid["wild1", "R", 1]["output_tokens"] != grid["wild1", "F", 1]["output_tokens"]
