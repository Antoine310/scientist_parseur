"""Synthetic public controls only, no held-out files required."""
import pytest

from scripts.h_plan import ROOT, summary


def test_family_units():
    raw = (ROOT/"plan.json").read_bytes()
    strata = summary(raw)["strata"]
    for k, total in [("families", 12), ("questions", 64), ("abstentions", 16),
                     ("configurations", 16), ("transitions_per_simulator", 16384)]:
        assert sum(d[k] for d in strata.values()) == total
    with pytest.raises(ValueError):
        summary(raw.replace(b"[4, 2]", b"[8, 1]"))


def test_pair_mutations():
    from scripts.h_controls import run
    from scripts.h_verify import profile

    assert len(set(run()["synthetic_rejections"])) == 6
    with pytest.raises(ValueError):
        profile(b"parameter bit MODE = 1'b0"*2)


def test_receipt_identity(tmp_path, monkeypatch):
    from scripts import h_receipt

    assert h_receipt.public()["configurations"] == 8
    for name in ("plan.json", "receipt.json"):
        raw = (ROOT/name).read_bytes()
        (tmp_path/name).write_bytes(raw.replace(b"8192", b"8191"))
    monkeypatch.setattr(h_receipt, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        h_receipt.public()


def test_abstention_controls():
    from scripts.h_score import controls

    outcomes = controls()
    assert [k for k, v in outcomes.items() if v["exact"]] == ["alternative"]
    assert outcomes["extra"]["extra"] == outcomes["omitted"]["missing"] == 1
    assert outcomes["extra"]["justified"] and not outcomes["same"]["justified"]
    assert outcomes["absent"]["status"] == "missing"


def test_terminal_is_not_trace():
    from scripts.h_score import grade

    def score(raw):
        return grade(dict(id="t", initial=3, steps=[{}, {}]),
                     dict(answers=dict(t=dict(trace=[1, 2], support=[1]))), raw, 3)

    raw = b'{"trace":[0,2],"support":[1],"witnesses":[]}'
    assert score(raw)["terminal"] and not score(raw)["trace"]
    assert score(raw.replace(b"0,2", b"1,2"))["exact"]
    for bad in (b"true,2", b"1.0,2", b"2", b"NaN,2"):
        assert score(raw.replace(b"0,2", bad))["status"] == "invalid"
    for bad in (b"[0]", b"[4]", b"[1,1]", b"[true]"):
        assert score(raw.replace(b"[1]", bad))["status"] == "invalid"
    assert score(raw.replace(b'{', b'{"support":[],', 1))["status"] == "invalid"


def test_separated_io(tmp_path, monkeypatch):
    from scripts import h_isolation as h
    from scripts.h_public import check

    assert check()["fields"] == ["format", "instructions", "source", "stimulus"]
    (tmp_path/"task.txt").write_text("task")
    tasks = [dict(id=str(n), initial=n, steps=[dict(a=0, b=1, d=n)]) for n in range(4)]
    oracle = dict(answers={"0": dict(trace=[3], support=[1])})
    monkeypatch.setattr(h, "records", lambda root: [(b"module fake;", tasks, oracle)])
    assert b"module fake" in h.single(tmp_path, 0)
    assert b"module fake" not in h.single(tmp_path, 0, b"{}")
    assert h.single(tmp_path, 0) != h.single(tmp_path, 1)
    for i in (-1, 32):
        with pytest.raises(ValueError):
            h.single(tmp_path, i)
