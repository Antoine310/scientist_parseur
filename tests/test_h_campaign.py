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
