"""Reconcile settled Q samples with the two exact scalar event sites."""
import argparse
import json
from pathlib import Path
import re

from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from rtlprep.completeness import run, write_json
from rtlprep.completeness_delta import compare
from rtlprep.completeness_observations import attach, check
from rtlprep.manifest import load_design
from rtlprep.sampled_nba import reconcile
from rtlprep.symbols import SignalResolver
from scripts.run_sampled_nba import BENCH, FIXTURE, ROOT, TARGET, TOP, decode

EVENTS = {1: ("PosEdge", "clk_i", 17), 3: ("NegEdge", "rst_ni", 34)}


def samples_and_oracle(trace):
    samples, pairs = [], {phase: [] for phase in EVENTS}
    last = None
    for line in trace.splitlines():
        if not line.startswith(b"NBA_PHASE"):
            continue
        match = re.fullmatch(rb"NBA_PHASE ([0-9]{1,2}) ([0-4]) ([0-7][0-9a-fA-F]) ([0-7][0-9a-fA-F])", line)
        check(match, "invalid phase syntax")
        trial, phase, before, after = match.groups()
        trial, phase, old, new = int(trial), int(phase), int(before, 16), int(after, 16)
        ordinal = len(samples)
        check(divmod(ordinal, 5) == (trial, phase) and trial < 32, "wrong phase order")
        check((old ^ new) & 0x60 != 0x60, "coincident_event_changes")
        check(old == (0x34 | (trial >> 4) if phase == 0 else last), "phase discontinuity")
        controls = (trial & 15) << 1
        check((new & 0x60) == (0x20, 0x60, 0x20, 0, 0x20)[phase], "unexpected clock/reset")
        check(new & 0x1e == controls, "changed controls")
        if phase in EVENTS:
            expected = 0
            if phase == 1:
                expected = (trial & 1) if trial & 4 else ((trial >> 1) & 1) if trial & 8 else (old & 1)
            pairs[phase].append((ordinal, expected, new & 1))
        else:
            check(old & 1 == new & 1, "Q changed outside an event")
        last = new
        samples.append({"id": ordinal, "before": decode(before), "after": decode(after)})
    check(len(samples) == 160, "incomplete phase population")
    return samples, pairs


def load(path):
    return json.loads(path.read_bytes())


def qualify(simulation, out):
    out.mkdir(parents=True)
    manifest = out / "manifest.json"
    write_json(manifest, {"top": TOP, "sources": [str(FIXTURE)]})
    static = out / "slang"
    check(run(load_design(manifest), ROOT, static, 60)[0] == "passed", "missing static measurement")
    baseline = load(static / "completeness.json")
    ast = load(static / "elaborated_ast.json")
    index = load(static / "rtl_index.json")
    flow = load(static / "rtl_dependencies.json")["register_flow"]
    info = load(simulation / "summary.json")
    meta = info["simulation"]
    path = simulation / "simulation.log"
    relative = FIXTURE.relative_to(ROOT).as_posix()
    check(info["binding"] == flow and info["trace_sha256"] == file_sha(path)
          and meta["tool"].startswith("Verilator 5.040 ") and meta["bench_sha256"] == file_sha(BENCH)
          and meta["fixture_sha256"] == file_sha(FIXTURE)
          and baseline["configuration"]["opened_files_sha256"] == {relative: meta["fixture_sha256"]},
          "unbound NBA provenance")
    trace = path.read_bytes()
    samples, pairs = samples_and_oracle(trace)
    resolver = SignalResolver(ast, index)
    rows = [r for r in baseline["items"] if r["family"] == "signal_event"]
    check(len(rows) == 2, "unexpected event population")
    after = baseline
    for phase, (edge, pin, column) in EVENTS.items():
        row, = [r for r in rows if r["source"] == {"file": relative, "line": 5, "column": column}]
        event = at(ast, row["ast_path"])
        check(event.get("edge") == edge and event.get("kind") == "SignalEvent"
              and resolver.resolve_exact(TOP, event["expr"]) == TOP + "." + pin, "event site mismatch")
        property_name = "late priority over early, else hold" if phase == 1 else "asynchronous clear"
        after = attach(after, row["id"], configuration_id=baseline["configuration_id"],
                       family="signal_event", path=row["ast_path"], property_name=f"{edge} {pin}: {property_name}",
                       premises=["binary settled Q before and after NBA", "isolated edge", "stable data and guards",
                                 "one scalar process, no internal execution observed"],
                       trace=trace, tool=meta["tool"], bench_sha256=meta["bench_sha256"], comparisons=pairs[phase])
    delta = compare(baseline, after)
    write_json(out / "event-delta.json", delta)
    check(all(c["after"]["semantic_fidelity"]["status"] == "observed_consistent" for c in delta["changes"])
          and len(delta["changes"]) == 2, "observed event counterexample")
    replay = reconcile(flow, index, TARGET, samples)
    check(replay == info["phases"], "phase replay mismatch")
    for n, item in enumerate(replay["items"]):
        spec = EVENTS.get(n % 5)
        expected = {"edge": spec[0], "signal": TOP + "." + spec[1]} if spec else None
        check(item["status"] == "matched_value" and item["event"] == expected, "event assignment mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    qualify(args.simulation, args.out)
