"""Measure and prove local backpressure on the pinned CV32E40P divider."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, materialize
from scripts.oracle_divider_backpressure_pr217 import FORMAL_TOP, formal_witness, replay
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_reset_formal_pr48 import FIXTURES, task

RTL = "rtl/cv32e40p_alu_div.sv"
BENCH = "divider_backpressure_pr217"
PROBE = "divider_backpressure_probe_pr217"


def prove(work, rtl):
    fixture = [FIXTURES / f"{stem}.sv" for stem in (PROBE, FORMAL_TOP)]
    plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
    evidence = {}
    for mode in ("prove", "cover", "bmc"):
        destination = work / mode
        top = FORMAL_TOP + ("_mutant" if mode == "bmc" else "")
        result = task(destination, [rtl, *fixture], top, mode, plugin=plugin, slang_top=PROBE)
        assert result["status"] == ("expected_counterexample" if mode == "bmc" else "passed"), result
        evidence[mode] = result
        if mode != "prove":
            result["witnesses"] = {p: formal_witness((destination / p).read_text(), mode == "bmc")
                                   for p in result["traces"]}
    assert set(evidence["cover"]["witnesses"].values()) == {"transfer_to_idle", "hold_nonzero_result_while_input_changes"}
    assert len(evidence["cover"]["witnesses"]) == 2
    assert list(evidence["bmc"]["witnesses"].values()) == ["mutant_drops_valid"]
    return evidence


def simulate(work, rtl):
    bench = FIXTURES / f"{BENCH}.sv"
    version = subprocess.check_output(["verilator", "--version"], text=True).strip()
    assert version.startswith("Verilator 5.040 ")
    build = work / "build.log"
    with build.open("w") as stream:
        subprocess.run(["verilator", "--binary", "--timing", "-Wno-TIMESCALEMOD", "--top-module", BENCH,
                        "--Mdir", str(work / "model"), str(rtl), str(bench)],
                       stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=180)
    log = work / "simulation.log"
    with log.open("w") as stream:
        subprocess.run([work / "model" / f"V{BENCH}"], stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=30)
    return {"verilator": version, "bench_sha256": file_sha(bench), "build_log_sha256": file_sha(build),
            "simulation_log_sha256": file_sha(log), **replay(log.read_text())}


def execute(out, official, formal):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {RTL: entry["blobs"][RTL]}
    summary = {"status": "failed", "scope": "standalone_divider_output_backpressure", "upstream_commit": COMMIT,
               "official_git_blobs": pins, "parameters": {"C_WIDTH": 32, "C_LOG_WIDTH": 6}}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry)
        rtl, = sources(official, pins)
        if formal:
            summary["assumptions"] = ["reset_asserted_initially", "clock_stable_when_reset_changes"]
            summary["tasks"] = prove(work, rtl)
        else:
            summary["simulation"] = simulate(work, rtl)
        sources(official, pins)
        if official.parent == work:
            verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        path = work / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None, args.formal)
