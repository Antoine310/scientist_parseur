import json

import pytest

from scripts.h28_oracle import answers, review


def score(name, **changes):
    reply = dict(answers()[name], why="à relire")
    reply.update(changes)
    return review(name, json.dumps(reply).encode())


def test_public_keys_and_missing_information():
    rows = answers()
    assert len(rows) == 17
    assert {k for k, r in rows.items() if r["alternative"]} == {"lsu2", "sram2"}
    for name in rows:
        assert score(name)["status"] == "review"
        assert not score(name, lines=[])["citations"]
        assert not score(name, values=[])["values"]
    assert score("sram1", values=["88", "ff", "ff", "ab"])["status"] == "mismatch"
    assert score("lsu1", values=["1", "22334411", "00001001", "1", "1"])["status"] == "mismatch"
    for name in ("lsu2", "sram2"):
        assert not score(name, alternative=[])["alternative"]
        assert not score(name, alternative=rows[name]["values"])["alternative"]
        assert score(name, lines=rows[name]["lines"][::-1]+["bogus"])["extra"] == ["bogus"]
        assert not score(name, lines=rows[name]["lines"]*2)["citations"]


def test_local_order_and_repeated_citations():
    assert not score("core/multiplier.sv", lines=["101", "102", "105", "109", "108", "97"])["citations"]
    assert not score("core/ex_stage.sv", lines=["420"])["citations"]
    assert score("mux0", why=" ")["status"] == "invalid"
    assert score("mux0", values=[1])["status"] == "invalid"


@pytest.mark.parametrize("raw", [b'{"why":"', b'[]', b'{"a":1,"a":2}', b'\xff', b'x'*32769])
def test_bad_candidate_input(raw):
    assert review("mux0", raw) == {"status": "invalid"}
