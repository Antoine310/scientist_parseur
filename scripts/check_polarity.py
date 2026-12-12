"""Rebind a binary complement and contrast it with the restricted C.J domain."""
import argparse
from pathlib import Path

from rtlprep.capture_audit import audit_capture
from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from rtlprep.completeness import run, write_json
from rtlprep.completeness_observations import attach, check, polarity_pairs
from rtlprep.composed_packed_casts import audit_packed_casts
from rtlprep.manifest import load_design
from scripts.run_packed_complement import FIXTURE, BENCH, ROOT, load, observe_fixture


def qualify(sim, out):
    out.mkdir(parents=True)
    manifest = out / "design.json"
    write_json(manifest, {"top": FIXTURE.stem, "sources": [str(FIXTURE)]})
    static = out / "slang"
    check(run(load_design(manifest), ROOT, static, 60)[0] == "passed", "incomplete elaboration")
    report = load(static / "completeness.json")
    ast, index, graph = [load(static / f"{stem}.json") for stem in
                         ("elaborated_ast", "rtl_index", "rtl_dependencies")]
    meta = load(sim / "summary.json")["fixture"]
    path = sim / "fixture/simulation.log"
    check(meta["fixture_sha256"] == file_sha(FIXTURE) and meta["bench_sha256"] == file_sha(BENCH)
          and meta["trace_sha256"] == file_sha(path) and meta["tool"].startswith("Verilator 5.040 "),
          "wrong simulation inputs")
    items = audit_capture(ast, index, graph)["items"]
    candidate, = [r["candidate"] for r in audit_packed_casts(ast, index, items, enable_complement=True)["items"]
                  if "candidate" in r]
    positions = candidate["positions_lsb_first"]
    origin, = [p["origin"] for p in positions if p["target_bit"] == 7]
    site, suffix = origin["ast_path"].rsplit("/", 1)
    row, = [r for r in report["items"] if r["ast_path"] == site]
    check(suffix == "operand" and origin["signal"] == "packed_complement.a" and origin["bit"] == 5
          and origin["inverted"] is True and candidate["target"]["signal"] == "packed_complement.joined"
          and at(ast, site)["op"] == "BitwiseNot", "unexpected complement")
    trace = path.read_bytes()
    observe_fixture(trace, positions)
    records = [tuple(int(tok, 16) for tok in line.split()[1:]) for line in trace.splitlines()
               if line.startswith(b"COMPLEMENT ")]
    check([(a, b) for a, b, _ in records] == [divmod(i, 16) for i in range(256)], "stimulus mismatch")
    # a[6:3] is the upper nibble. Its bit 5 occupies packed position 6.
    pairs = polarity_pairs(((a * 16 + b, y >> 7) for a, b, y in records), 6)
    comparisons = [(n, 1 - ((a >> 2) & 1), y >> 7) for n, (a, _, y) in enumerate(records)]
    qualified = attach(report, row["id"], configuration_id=report["configuration_id"],
                       family="unary_operator", path=site, property_name="joined[7] == ~a[5]",
                       premises=["binary combinational ports", "all 256 (a,b) stimuli", "settled after #1"],
                       trace=trace, tool=meta["tool"], bench_sha256=meta["bench_sha256"], comparisons=comparisons)
    write_json(out / "qualified.json", qualified)
    write_json(out / "pairs.json", pairs)
    check(pairs["changed_pairs"] == pairs["matched_pairs"] == 128 and pairs["mismatches"] ==
          {"copy": 256, "complement": 0, "zero": 128, "one": 128}, "polarity mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    qualify(args.simulation, args.out)
