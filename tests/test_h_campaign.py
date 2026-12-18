import json

import pytest

from scripts.h_views import ARMS, build, control, decode, message


def test_public_views():
    pytest.importorskip("pyslang")
    counts = control()
    assert set(counts) == set(ARMS)
    assert counts["R1"] == 3 and sum(counts.values()) == 27


def test_line_fidelity():
    pytest.importorskip("pyslang")
    rtl = b"module target;\n // blank\n\n\nendmodule"
    for mode in ARMS[3:]:
        numbers, buf = build(rtl, mode)
        doc = decode(mode, buf.encode())
        assert [r["excerpt"] for r in doc["records"]] == rtl.decode().splitlines()
        assert numbers == list(range(1, 6))
    obj = json.loads(buf)
    obj["relations"][0][0] = -1
    with pytest.raises(ValueError):
        decode("R9", json.dumps(obj).encode())


def test_no_key():
    task = dict(initial=1, steps=[], id="SECRET", support="SECRET")
    for mode in ARMS:
        assert b"SECRET" not in message(b"question", task, mode, [])


def test_historical_rates_and_margin():
    from scripts.h_cost import RATES, estimate

    assert estimate(RATES["Terra"], 1000, 512) == 3624000
    assert estimate(RATES["Sol"], 1000, 512) == 7248000
    for bad in (-1, 0, True, 2049):
        with pytest.raises(ValueError):
            estimate(RATES["Terra"], 1, bad)


def test_deduplicate_within_question_only():
    from scripts.h_cost import measure

    class Bytes:
        encode_ordinary = staticmethod(str.encode)

    rows = [dict(index=i, mode=m, raw=b"x", build_ns=0, render_ns=0, missing=0)
            for i in range(32) for m in ARMS]
    result = measure(rows, Bytes())
    assert result["distinct"] == result["input_tokens"] == 32
    with pytest.raises(ValueError):
        measure(rows[:-1], Bytes())
    with pytest.raises(ValueError):
        measure(rows+[rows[0]], Bytes())


def test_rehearsal():
    from scripts.h_rehearsal import public, isolated, reserve, RATES

    assert public()["synthetic_rejections"] == ["input", "trial", "total"]
    isolated(message(b"toy", dict(initial=0, steps=[]), "R0", []))
    with pytest.raises(ValueError):
        isolated(b'{"oracle":"no"}')
    with pytest.raises(ValueError, match="duplicate reservation"):
        reserve(RATES["Terra"], [(1, 10), (1, 10)], output=1, cap=100,
                per_trial=1000000, total=2000000)
