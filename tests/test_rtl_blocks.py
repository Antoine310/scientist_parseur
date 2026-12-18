import pytest

from scripts.rtl_blocks import retrieve

pytest.importorskip("pyslang")


def test_syntax_and_collisions():
    files = {"m": '// m u();\nm #(.B(f(2))) u(\n .x(")"), /* ; */\n .y(f(1)));\n',
             "n": "other u(.p(p)); other v(.b(b));"}
    result = retrieve(files, [["top.u", "x"], ["top.v", "b"]])
    assert result["candidates"] == {"u": 2, "v": 1}
    assert result["blocks"]["m"] == [dict(name="u", first=2, last=4)]
    assert len(result["excerpt"]["n"]) == 1
    assert result["excerpt"]["m"][0] == "2 m #(.B(f(2))) u("


@pytest.mark.parametrize("text", ['string s="m u();";', "m u(.x(x);", "m u[2]();",
                                  "m u2();", "call(u());"])
def test_missing(text):
    r = retrieve({"a": text}, [["top.u", "d"]])
    assert r["candidates"] == {"u": 0} and not r["excerpt"]


def test_ignore_port_and_parent():
    files = {"f": "m u(.a(a),.b(b));"}
    assert retrieve(files, [["a.u", "a"]]) == retrieve(files, [["b.u", "b"]])


def test_manifest_only(tmp_path):
    import hashlib
    import json
    from scripts.cpu_blocks import read_files

    directory = tmp_path / "rq-nba-decisions"
    directory.mkdir()
    raw = b"module top; m u(); endmodule"
    (tmp_path/"f.sv").write_bytes(raw)
    manifest = {"checksums": {"f.sv": hashlib.sha256(raw).hexdigest()}}
    (directory/"test.json").write_text(json.dumps(manifest))
    assert read_files(tmp_path, "test", tmp_path) == {"f.sv": raw.decode()}
    (tmp_path/"f.sv").write_bytes(raw+b" ")
    with pytest.raises(ValueError):
        read_files(tmp_path, "test", tmp_path)


def test_wrong_instance_on_right_line():
    from scripts.check_blocks import check_lines

    files = {"m": "t u();\nt v();"}
    targets = [["top.u", "a"], ["top.v", "b"]]
    result = dict(retrieve(files, targets), targets=targets)
    expected = [["x", "m", 1], ["z", "m", 2]]
    assert check_lines(result, files, expected) == [True, True]
    assert check_lines(result, files, expected[::-1]) == [False, False]
    result["excerpt"]["m"][0] += "!"
    with pytest.raises(ValueError):
        check_lines(result, files, expected)


def test_common_budget_is_paired():
    from scripts.check_blocks import MODES, summary

    prices = dict.fromkeys(MODES, 2048)
    rows = {"x": dict(tokens=dict(prices, R2=2049)), "y": dict(tokens=dict(prices, R3=2049))}
    out = summary(rows)["budgets"]
    assert out["2048"]["blocks_and_views"] == []
    assert out["8192"]["all_six"] == ["x", "y"]
