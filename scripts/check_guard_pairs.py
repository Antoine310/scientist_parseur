"""Check guard conjunctions and, separately, two always-defined output bits."""
import argparse
from itertools import product
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.guard_pairs import analyze
from scripts.check_slice_writers import FIX, inputs, measure, write_json
from scripts.run_integral_conversion_chains import simulate_fixture


def verify(result):
    lines = {r["id"]: r["source"]["line"] for r in result["items"]}
    pairs = {tuple(sorted(lines[k] for k in p["sites"])): p for p in result["pairs"]}
    assert len(pairs) == 6 and pairs[5, 6]["relation"] == "disjoint"
    for (l, r), pair in pairs.items():
        if r == 6:
            assert pair["conjunction"] == "unassessed" and "witnesses" not in pair
            continue
        expected = []
        for a, b in product((0, 1), repeat=2):
            enabled = {3: a, 4: 1-a, 5: b}
            if enabled[l] and enabled[r]:
                expected.append({"guard_pairs.a": a, "guard_pairs.b": b})
        assert pair["conjunction"] == ("satisfiable" if expected else "exclusive")
        assert pair["witnesses"] == expected


def check(mixed, out):
    source = FIX / "guard_pairs.sv"
    result = analyze(*measure(source, out)[:3])
    verify(result)
    other = analyze(*inputs(mixed / "slang")[:3])
    cross, = [p for p in other["pairs"] if p["relation"] == "cross_process"]
    assert cross["witnesses"] == [{"slice_writers.b": 1, "slice_writers.c": 1}]
    write_json(out / "mixed.json", other)
    sim, trace = simulate_fixture(out.resolve(), source, FIX / "guard_pairs_tb.sv")
    rows = [s.split()[1:] for s in trace.splitlines() if s.startswith(b"GUARD ")]
    assert len(rows) == 64
    for i, row in enumerate(rows):
        a, b, d, q = [int(x, 2) for x in row]
        assert [a, b, d] == [i >> 5, i >> 4 & 1, i & 15]
        initial = d & 3 if a else d >> 2
        high = d & 1 if b else initial >> 1
        low = d >> 3 if a and b else initial & 1
        assert q == 2*high + low
    write_json(out / "guards.json", dict(population=result, simulation=sim, trace_sha256=file_sha(out / "simulation.log")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mixed", type=Path)
    parser.add_argument("out", type=Path)
    check(**vars(parser.parse_args()))
