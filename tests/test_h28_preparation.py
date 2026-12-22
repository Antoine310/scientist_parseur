from copy import deepcopy
from hashlib import sha256

import pytest

from rtlprep.operator_lookup import encode
from scripts.h28_accounting import estimate, reconcile, slots
from scripts.h28_audit import audit_order, check_messages, check_totals, compare, source_rows, verify
from scripts.h28_contexts import REPLACE, read, render
from scripts.h28_oracle import answers
from scripts.h28_prepare import emit, reserve, schedule, summarize
from scripts.h28_questions import cross_questions
from scripts.rq3_responses import Fixture, Tariff


class ByteCounter:
    def encode_ordinary(self, s):
        return s.encode()


def package(tmp_path):
    out = tmp_path/"messages"
    out.mkdir()
    cases = {}
    for case in answers():
        arms = "ABPQ" if case.startswith(("lsu", "sram")) else "ABRF"
        fallback = case.startswith("wild")
        views = dict(zip(arms, arms))
        if fallback:
            views["F"] = "R"
        panel = ("cpu" if case.startswith("core/") else "cv32e40p" if case.startswith("lsu")
                 else "cva6-rv64" if case.startswith("sram") else "pilot")
        cases[case] = emit(out, ByteCounter(), case, panel, "Question "+case, views, fallback)
    result = dict(cases=cases, schedule=schedule(cases), keys_sha256=sha256(encode(answers())).hexdigest(),
                  execution=dict(api_calls=0, spend_nusd=0, model=None, output_tokens=None,
                                 total_tokens=None, authorized=False))
    result["per_pass"] = summarize(cases)
    result["scheduled_input_tokens"] = 2*sum(
        c["input_tokens"] for entry in cases.values() for c in entry["arms"].values())
    raw = encode(result)
    (tmp_path/"manifest.json").write_bytes(raw)
    return result, sha256(raw).hexdigest()


def test_reserve_and_development_are_distinct():
    lock = reserve()
    assert lock["future"]["status"] == "blocked" and not lock["private_opened"]
    assert lock["public_counts"]["questions"] == 72
    for stem, prefix in [("cv32e40p", "lsu"), ("cva6-rv64", "sram")]:
        tasks = list(cross_questions(stem))
        assert [n for n, _ in tasks] == [prefix+str(i) for i in range(3)]
        assert [q.count("?") for _, q in tasks] == [0, 0, 1]
    with pytest.raises(ValueError):
        list(cross_questions("other"))


def test_separate_delivery_and_authenticated_pin(tmp_path):
    m, pin = package(tmp_path)
    assert verify(tmp_path, pin, ByteCounter()) == m
    assert len(slots(m, pin)) == 136
    assert len(list((tmp_path/"messages").iterdir())) == 66
    assert summarize(m["cases"])["cv32e40p"]["questions"] == 3
    with pytest.raises(ValueError):
        check_totals(dict(m, scheduled_input_tokens=0))
    with pytest.raises(ValueError):
        verify(tmp_path, "0"*64, ByteCounter())
    with pytest.raises(ValueError):
        read(tmp_path/"manifest.json", "0"*64)
    leak = tmp_path/"messages"/"oracle.json"
    leak.write_bytes(b"{}")
    with pytest.raises(ValueError):
        check_messages(tmp_path/"messages", m["cases"], ByteCounter())
    leak.unlink()
    p = next((tmp_path/"messages").iterdir())
    p.write_bytes(p.read_bytes()[:-1])
    with pytest.raises(ValueError):
        verify(tmp_path, pin, ByteCounter())


def test_schedule_reversals_and_hashes(tmp_path):
    m, pin = package(tmp_path)
    cases, grid = m["cases"], m["schedule"]
    audit_order(cases, grid)
    for bad in (grid[:-1], grid[:68]*2, grid[::-1], [grid[1], grid[0]]+grid[2:]):
        with pytest.raises(ValueError):
            audit_order(cases, bad)
    edited = deepcopy(m)
    edited["schedule"][0]["sha256"] = "x"
    with pytest.raises(ValueError):
        audit_order(cases, edited["schedule"])
    with pytest.raises(ValueError):
        slots(edited, pin)


def test_same_wiring_and_both_physical_cuts_required():
    src = {k: ("always_comb\n"*165).encode() for k in "STM"}
    blocks = [dict(tag=k, first=lo, last=hi, owner=name, slot=slot, P=b"p", Q=b"q")
              for k in "STM" for lo, hi, name, slot in REPLACE.get(k, [])]
    for arm in "PQ":
        view = render("cva6-rv64", src, blocks, arm)
        assert view.count("M:115-123 always_comb") == 2
        assert "M:115" not in source_rows(view) and "S:80" in source_rows(view)
        with pytest.raises(ValueError):
            render("cva6-rv64", src, blocks[:-1], arm)
    with pytest.raises(ValueError):
        source_rows("S:80 a\nS:80 b")
    views = {a: "S:1 a\n" for a in "ABPQ"}
    compare(views, {"S": b"a\n"}, [], {"S:1"})
    for a in views:
        with pytest.raises(ValueError):
            compare(dict(views, **{a: "S:1 b\n"}), {"S": b"a\n"}, [], {"S:1"})


def test_offline_capacity_has_no_authorization(tmp_path):
    m, pin = package(tmp_path)
    price = Tariff("test", 2, 1, 4, 4096, 1024)
    budget = estimate(m, pin, price, 10, 5120)
    assert not budget["authorized"]
    assert budget["reservation_nusd"] == 136*(4096*2+1024*4)
    for extra, window in [(4096, 6000), (0, 5119), (-1, 5200)]:
        with pytest.raises(ValueError):
            estimate(m, pin, price, extra, window)


def test_local_mock_receipt_replay_and_subtotals(tmp_path):
    m, pin = package(tmp_path)
    plan = list(slots(m, pin).items())
    mock = Fixture()
    raw = mock.send(mock.prepare("synthetic"))
    rows = [dict(slot=k, sha256=t["sha256"], response=raw, elapsed_ns=10) for k, t in plan[:2]]
    result = reconcile(m, pin, mock.model, mock.tariff, rows[:1])
    assert result["missing"] == 135 and result["scientific_verdict"] is None
    assert result["receipts"][0]["grading"] == {"status": "invalid"}
    assert result["observed_only"] == dict(input_tokens=1000, output_tokens=100, total_tokens=1100,
                                           cached_tokens=200, reasoning_tokens=40, elapsed_ns=10,
                                           cost_nusd=1250000)
    for bad in (rows, rows[1:], [dict(rows[0], sha256="other")]):
        with pytest.raises(ValueError):
            reconcile(m, pin, mock.model, mock.tariff, bad)


def test_budget_or_refusal_can_never_be_graded(tmp_path):
    import json
    m, pin = package(tmp_path)
    slot, trial = next(iter(slots(m, pin).items()))
    mock = Fixture()
    for status in ("budget_exceeded", "service_refusal"):
        data = json.loads(mock.send(mock.prepare("synthetic")))
        if status == "budget_exceeded":
            data.update(status="incomplete", incomplete_details=dict(reason="max_output_tokens"))
        else:
            data["output"][0]["content"] = [dict(type="refusal", refusal="no")]
        item = dict(slot=slot, sha256=trial["sha256"], elapsed_ns=2, response=encode(data))
        result = reconcile(m, pin, mock.model, mock.tariff, [item])
        assert result["receipts"][0]["status"] == status
        assert result["receipts"][0]["grading"] is None
        assert result["observed_only"]["total_tokens"] == 1100
