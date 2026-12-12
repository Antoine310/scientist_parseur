"""Compare named-RHS coordinate reconstruction with a direct permutation oracle."""
import argparse
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.concat_coordinates import analyze
from scripts.check_slice_writers import FIX, measure, write_json
from scripts.run_integral_conversion_chains import simulate_fixture


def check(out):
    source = FIX / "concat_coordinates.sv"
    ast, report, index, _ = measure(source, out)
    pop = analyze(ast, report, index)
    site, = pop["items"]
    edges = site["copy_lsb_first"]
    sim, trace = simulate_fixture(out.resolve(), source, FIX / "concat_coordinates_tb.sv")
    rows = [s.split()[1:] for s in trace.splitlines() if s.startswith(b"COPY ")]
    assert len(rows) == 64
    for i, row in enumerate(rows):
        value, q, r = [int(x, 2) for x in row]
        assert value == i and q == ((i & 3) << 2 | i >> 4) and r == (i >> 2 & 3)
        observed = {"concat_coordinates.q": (q, 6), "concat_coordinates.r": (r, 1)}
        assert len(edges) == 6
        for edge in edges:
            word, offset = observed[edge["target"]]
            assert edge["signal"] == "concat_coordinates.data"
            assert (word >> (edge["bit"]-offset) & 1) == (value >> edge["source_bit"] & 1)
    write_json(out / "copy.json", dict(population=pop, simulation=sim, trace_sha256=file_sha(out / "simulation.log")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
