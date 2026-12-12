"""Cross-check a two-edge intermodule model against observed top ports."""
import argparse
from pathlib import Path
import re

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.completeness_observations import check, polarity_pairs
from rtlprep.guarded_transfers import unroll
from scripts.check_guard_chain import SOURCE, TOP
from scripts.check_guard_table import controls, oracle, verify
from scripts.run_integral_conversion_chains import simulate_fixture

BENCH = SOURCE.with_stem("guard_chain_tb")
OUTPUT = TOP + ".result"


def phases(trace):
    results = []
    for line in trace.splitlines():
        if not line.startswith(b"EDGE"):
            continue
        match = re.fullmatch(rb"EDGE ([0-9]{1,2}) ([0-4]) ([01]) ([01]{5}) ([01])", line)
        check(match, "invalid observation")
        trial, phase, clk, pins, value = match.groups()
        n, p = divmod(len(results), 5)
        check((int(trial), int(phase)) == (n, p) and n < 64, "phase order")
        check(int(clk) == int(p in (1, 4)) and int(pins, 2) == (n & 31 if p < 3 else 31 - (n & 31)),
              "wrong stimulus")
        results.append(int(value))
    check(len(results) == 320, "incomplete trace")
    return [results[i:i+5] for i in range(0, 320, 5)]


def compare(transfer, trace):
    rows = []
    for n, observed in enumerate(phases(trace)):
        initial = n >> 5
        first = oracle(n, initial)
        second = oracle(n ^ 31, first)
        prediction = unroll(transfer, [controls(n), controls(n ^ 31)], initial, OUTPUT)
        check([r["output"] for r in prediction] == [first, second], "model differs from oracle")
        check(observed == [initial, first, first, first, second], f"port counterexample at trial {n}")
        held = unroll(transfer, [controls(n), controls(0)], initial, OUTPUT)
        check(held[1]["output"] == first and not held[1]["orders"], "counterfactual hold mismatch")
        rows.append({"trial": n, "observed": observed, "prediction": prediction})
    paired = polarity_pairs(((r["trial"], r["observed"][1]) for r in rows), 1)
    check(paired["changed_pairs"] == 4 and paired["matched_pairs"] == 32, "unexpected paired effect")
    return {"first_edge_pairs": paired, "trials": rows, "modeled_only_hold_checks": 64,
            "scope": "settled_binary_ports_two_edges_no_internal_execution_claim"}


def run(out):
    transfer = verify(out)
    meta, trace = simulate_fixture(out, SOURCE, BENCH)
    check(meta["fixture_sha256"] == file_sha(SOURCE) and meta["bench_sha256"] == file_sha(BENCH),
          "changed simulation input")
    result = compare(transfer, trace)
    write_json(out / "trace.json", {**result, "simulation": meta, "configuration_id": transfer["model"]["configuration_id"],
                                    "transfer_sha256": file_sha(out / "transfer.json"),
                                    "trace_sha256": file_sha(out / "simulation.log")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
