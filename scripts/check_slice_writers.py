"""Measure explicit NBA destination coordinates against hand-written expectations."""
import argparse
from pathlib import Path

from rtlprep.completeness import run, write_json
from rtlprep.manifest import load_design
from rtlprep.slice_writers import inventory
from scripts.check_local_writers import inputs

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"


def measure(source, out, *, root=ROOT):
    out.mkdir(parents=True)
    manifest = out / "manifest.json"
    write_json(manifest, {"top": source.stem, "sources": [str(source.resolve())]})
    run(load_design(manifest), root, out / "slang", 60)
    ast, report, index, _ = inputs(out / "slang")
    result = inventory(ast, report, index)
    write_json(out / "writers.json", result)
    return ast, report, index, result


def check(out):
    *_, result = measure(FIX / "slice_writers.sv", out)
    rows = sorted(result["items"], key=lambda r: r["source"]["line"])
    assert [r["source"]["line"] for r in rows] == [4, 5, 7, 9, 10]
    assert [r["target"] for r in rows] == ["slice_writers.q"]*3 + ["slice_writers.dyn"]*2
    assert [r.get("bits") for r in rows] == [[6, 7, 8, 9], [4, 5, 6, 7], [2, 3, 4, 5], None, [0]]
    assert rows[3]["reason"] == "nonliteral_selection"
    p, q, r, s, t = [x["process"] for x in rows]
    assert p == q and s == t and len({p, r, s}) == 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
