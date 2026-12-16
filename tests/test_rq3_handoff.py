import asyncio
import ctypes.util
from hashlib import sha256
import sys

import pytest

from scripts import rq3_handoff as hand
from scripts.audit_rq3_handoff import reconcile

CALLS = [dict(name="site", arguments={"n": i}) for i in range(3)]
REPLIES = [{"text": f"reply {i}"} for i in range(3)]
D = {"question": "public", "allowed_calls": CALLS}


def ack(session):
    return hand.frame(dict(witness=sha256(session.payload[:-1]).hexdigest(),
                           replies=[e["response"] for e in session.events]))


@pytest.mark.parametrize("line", [
    b"{}\n", b'{"call":{},"call":{}}\n', b"{}",
    hand.frame({"call": dict(CALLS[0], path="extra")}),
    hand.frame({"call": dict(name="site", arguments={"n": False})}),
    hand.frame({"call": dict(name="site", arguments={"n": 3})}),
    hand.frame({"call": dict(name="unknown", arguments={"n": 0})}),
    b"x"*65536 + b"\n",
])
def test_bad_request_closes_session(line):
    session = hand.Session(D, REPLIES)
    with pytest.raises(ValueError):
        session.step(line)
    assert session.events == []
    with pytest.raises(ValueError, match="closed"):
        session.step(hand.frame({"call": CALLS[0]}))


def test_no_tools_or_repetition():
    req = hand.frame({"call": CALLS[0]})
    with pytest.raises(ValueError):
        hand.Session({"question": "x"}, []).step(req)
    session = hand.Session(D, REPLIES)
    assert session.step(req) == hand.frame(REPLIES[0])
    with pytest.raises(ValueError):
        session.step(req)
    with pytest.raises(ValueError, match="duplicate"):
        hand.Session(dict(allowed_calls=CALLS[:2]+CALLS[:1]), REPLIES)
    with pytest.raises(ValueError, match="scope"):
        hand.Session(D, REPLIES[:2])


def test_forged_and_early_receipts():
    session = hand.Session(D, REPLIES)
    with pytest.raises(ValueError):
        session.step(ack(session))
    with pytest.raises(ValueError):
        hand.Session({"question": "a"}, []).step(ack(hand.Session({"question": "b"}, [])))
    with pytest.raises(ValueError):
        hand.frame({"text": "a"*65536})


@pytest.mark.parametrize("failure", [asyncio.TimeoutError, OSError])
def test_interrupted(monkeypatch, failure):
    async def stop(*args):
        raise failure()
    monkeypatch.setattr(hand, "exchange", stop)
    session = hand.Session(D, REPLIES)
    expected = "timeout" if failure == asyncio.TimeoutError else "integration_error"
    assert asyncio.run(hand.probe(session)) == expected
    assert session.closed


def test_reconcile_and_tamper():
    plan = {"case": {"arms": dict(A={}, B={}, C={}, D=D)}}
    rows = []
    for arm, msg in plan["case"]["arms"].items():
        session = hand.Session(msg, REPLIES if arm == "D" else [])
        for call in msg.get("allowed_calls", []):
            session.step(hand.frame(dict(call=call)))
        assert session.step(ack(session)) is None
        rows.append(dict(case="case", arm=arm, status="receipt", events=session.events,
                         message=sha256(session.payload[:-1]).hexdigest(),
                         message_bytes=len(session.payload)-1))
    assert reconcile(plan, {"case": REPLIES}, rows)["exchanges"] == 3
    for invalid in [rows[:-1], [rows[0]]+rows[:-1], rows[:-1]+[dict(rows[-1], events=[])]]:
        with pytest.raises(ValueError):
            reconcile(plan, {"case": REPLIES}, invalid)
    with pytest.raises(ValueError):
        reconcile(plan, {"case": REPLIES[::-1]}, rows)


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="fixed Linux witness requires libseccomp")
def test_real_probe_is_single_use():
    session = hand.Session(D, REPLIES)
    assert asyncio.run(hand.probe(session)) == "receipt"
    assert len(session.events) == 3
    with pytest.raises(ValueError, match="used"):
        asyncio.run(hand.probe(session))
