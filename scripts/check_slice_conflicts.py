"""Hand-derived intersections and independent mask oracle for ordered writes."""
import argparse
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.slice_conflicts import intersections, ordered, updates
from scripts.check_slice_writers import FIX, measure
from scripts.run_integral_conversion_chains import simulate_fixture


def check(out):
    *_, pop = measure(FIX / "slice_writers.sv", out / "mixed")
    pairs = intersections(pop)
    lines = {r["id"]: r["source"]["line"] for r in pop["items"]}
    assert {tuple(sorted(map(lines.get, p["sites"]))): (p["relation"], p.get("bits")) for p in pairs} == {
        (4, 5): ("same_process", [6, 7]), (4, 7): ("disjoint", []),
        (5, 7): ("cross_process", [4, 5]), (9, 10): ("unknown", None)}
    source = FIX / "slice_order.sv"
    ast, report, index, writers = measure(source, out / "ordered")
    steps = ordered(ast, report, index, writers["items"][0]["process"])
    sim, trace = simulate_fixture(out.resolve(), source, FIX / "slice_order_tb.sv")
    rows = [line.split()[1:] for line in trace.splitlines() if line.startswith(b"ORDER ")]
    assert len(rows) == 1024
    distinguish = 0
    predictions = []
    for i, row in enumerate(rows):
        a, b, x, y, prior, observed = [int(s, 2) for s in row]
        assert [a, b, x, y, prior] == [i >> 9, i >> 8 & 1, i >> 4 & 15, i & 15, 0x25]
        values = dict(zip(("slice_order.a", "slice_order.b", "slice_order.x", "slice_order.y"), (a, b, x, y)))
        expected = (x << 2 | prior & 3) if a else prior
        if b:
            expected = expected & 48 | y

        def apply(sequence):
            result = prior
            for bit, (value, _) in updates(sequence, values).get("slice_order.q", {}).items():
                result ^= ((result >> (bit-4) & 1) ^ value) << (bit-4)
            return result

        predictions.append(apply(steps))
        assert predictions[-1] == observed == expected
        distinguish += apply(reversed(steps)) != expected
    assert distinguish == 192
    write_json(out / "comparison.json", dict(pairs=pairs, steps=steps, simulation=sim,
               predictions=predictions, reversed_mismatches=distinguish, trace_sha256=file_sha(out / "simulation.log")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
