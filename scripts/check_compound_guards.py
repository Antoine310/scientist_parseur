"""Compare the hand-enumerated enable set with scalar predictions and ports."""
import argparse
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.completeness import run, write_json
from rtlprep.local_transition import bind, predict
from rtlprep.local_writers import isolate
from rtlprep.manifest import load_design
from scripts.check_local_writers import inputs
from scripts.run_integral_conversion_chains import ROOT, simulate_fixture

TOP = "compound_guards"
SOURCE = ROOT / "tests/fixtures/compound_guards.sv"


def check(out):
    out.mkdir(parents=True)
    manifest = out / "design.json"
    write_json(manifest, {"top": TOP, "sources": [str(SOURCE)]})
    static = out / "slang"
    assert run(load_design(manifest), ROOT, static, 60)[0] == "passed"
    ast, report, index, flow = inputs(static)
    population = isolate(ast, report, index, flow)
    bound = {r["target"]: bind(r, flow, index) for r in population["items"]}
    assert len(bound) == 2
    sim, trace = simulate_fixture(out, SOURCE, SOURCE.with_stem(TOP + "_tb"))
    lines = [r.split()[1:] for r in trace.splitlines() if r.startswith(b"GUARD ")]
    assert len(lines) == 32
    rows = []
    for n, (trial, word, prior, post, other) in enumerate(lines):
        assert (int(trial), int(word, 2), int(prior)) == (n, n % 16, n // 16)
        pins = {TOP + "." + k: int(v) for k, v in zip("abcd", word.decode(), strict=True)}
        pins[TOP + ".q"] = int(prior)
        result = predict(bound[TOP + ".q"], pins)
        enabled = (n >> 1 & 7) in (1, 3, 4, 5, 7)
        expected = n % 2 if enabled else n // 16
        assert int(post) == expected == result["post"] and int(other) == (n >> 3 & 1)
        assert result["modeled_writer_line"] == (3 if enabled else None)
        rows.append(result)
    write_json(out / "guard.json", {"population": population, "simulation": sim, "rows": rows,
                                    "trace_sha256": file_sha(out / "simulation.log")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
