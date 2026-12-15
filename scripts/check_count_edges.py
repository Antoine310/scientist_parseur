"""Directed nominal observations versus a separate binary event-boundary table."""
import argparse
from itertools import product
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.local_transition import bind, isolated_edge
from rtlprep.local_writers import isolate
from scripts.check_local_writers import inputs
from scripts.prepare_heldout_rtl_views import PRIM, REVISION, UNITS, check_sources
from scripts.run_integral_conversion_chains import ROOT, simulate_fixture

TOP = "prim_count"
PINS = [TOP + "." + name for name in ("clk_i", "rst_ni", "err_d", "err_q")]
BENCH = ROOT / "tests/fixtures/prim_count_edges_tb.sv"


def boundary(word):
    return dict(zip(PINS, map(int, word), strict=True))


def table(bound):
    rows = []
    for clk, rst, data, q, changed in product((0, 1), repeat=5):
        old = boundary([clk, rst, data, q])
        pin = PINS[changed]
        new = {**old, pin: 1 - old[pin]}
        result = isolated_edge(bound, old, new)
        expected = q
        if changed == 1 and rst:
            expected = 0
        if changed == 0 and not clk:
            expected = data if rst else 0
        assert result["post"] == expected
        rows.append({"inputs": [clk, rst, data, q], "changed": pin, **result})
    return rows


def replay(trace, bound):
    lines = [row.split()[1:] for row in trace.splitlines() if row.startswith(b"COUNT_EDGE")]
    assert len(lines) == 128
    rows = []
    for ordinal, (trial, phase, before, after, count) in enumerate(lines):
        n, p = divmod(ordinal, 8)
        assert (n, p) == (int(trial), int(phase))
        a, b = boundary(before.decode()), boundary(after.decode())
        states = ("00", "01", "11", "01", "11", "10", "00", "10", "00")
        assert (before[:2].decode(), after[:2].decode()) == states[p:p+2]
        value, step = divmod(n, 4)
        assert int(count, 2) == (0, value, value, min(3, value+step), 0, 0, 0, 0)[p]
        prediction = isolated_edge(bound, a, b)
        gold = a[PINS[2]] if p in (1, 3) else 0 if p in (4, 6) else a[PINS[3]]
        if b[PINS[3]] != gold or prediction["post"] != gold:
            raise ValueError(f"observed error register mismatch at {ordinal}")
        rows.append({"trial": n, "phase": p, "pre_data": a[PINS[2]], **prediction})
    return rows


def check(root, census, out):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("use a separate report directory")
    check_sources(root)
    base = census / TOP / "slang"
    ast, report, index, flow = inputs(base)
    files = UNITS[TOP][2]
    config = report["configuration"]
    assert config["top"] == TOP and config["defines"] == ["SYNTHESIS"] and config["declared_sources"] == list(files)
    assert config["include_dirs"] == [PRIM.rstrip("/")]
    assert all(config["opened_files_sha256"][name] == file_sha(root / name) for name in files)
    candidates = isolate(ast, report, index, flow)
    record, = [r for r in candidates["items"] if r["target"] == PINS[3]]
    bound = bind(record, flow, index)
    assert bound[0]["events"] == [{"edge": "PosEdge", "signal": PINS[0]}, {"edge": "NegEdge", "signal": PINS[1]}]
    out.mkdir(parents=True)
    sim, trace = simulate_fixture(out, root / files[-1], BENCH,
                                  dependencies=["-DSYNTHESIS", "-I" + str(root / PRIM),
                                                *(root / name for name in files[:-1])])
    observations = replay(trace, bound)
    check_sources(root)
    write_json(out / "edges.json", {"configuration_id": report["configuration_id"], "revision": REVISION,
               "population": candidates["population"], "writer": record, "simulation": sim,
               "boundary_table": table(bound), "observations": observations,
               "observed_data": sorted({r["pre_data"] for r in observations if r["phase"] in (1, 3)}),
               "trace_sha256": file_sha(out / "simulation.log")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "census", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.root, args.census, args.out)
