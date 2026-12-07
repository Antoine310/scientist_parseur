"""Simulate and prove the pinned flip-flop register file on three bank profiles."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, materialize
from scripts.oracle_register_file_pr220 import COVERS, MODES, MUTANT, PROBE, PROFILES, TOP, replay, witness
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_reset_formal_pr48 import FIXTURES, task

RTL = "rtl/cv32e40p_register_file_ff.sv"
PIN = EXTRA_BLOBS[RTL]
SIM = "register_file_sim_pr220"
SCOPE = "pinned_flip_flop_register_file_port_priority"
ASSUMPTIONS = ["initial_reset_asserted", "clock_stable_when_reset_changes", "constant_independent_read_addresses"]


def prove(work, rtl):
    fixture = [FIXTURES / f"{stem}.sv" for stem in (PROBE, TOP)]
    plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
    results = {}
    for mode in MODES:
        out = work / mode
        top = TOP + ("_mutant" if mode == "bmc" else "")
        options = {"depth": 4, "engine": "bitwuzla"} if mode == "prove" else {}
        report = task(out, [rtl, *fixture], top, mode, plugin=plugin, slang_top=PROBE, **options)
        assert report["status"] == ("expected_counterexample" if mode == "bmc" else "passed"), report
        log = (out / "work/model/design.log").read_text()
        assert "is used but has no driver" not in log and "Warning: input port " not in log
        if mode != "prove":
            traces = report["traces"]
            labels = {path: witness((out / path).read_text(), mode == "bmc") for path in traces}
            assert len(labels) == len(set(labels.values())) and set(labels.values()) == ({MUTANT} if mode == "bmc" else COVERS)
            report["witnesses"] = labels
        results[mode] = report
    return results


def simulate(work, rtl):
    fixtures = [FIXTURES / f"{stem}.sv" for stem in (PROBE, SIM)]
    version = subprocess.check_output(["verilator", "--version"], text=True).strip()
    assert version.startswith("Verilator 5.040 ")
    build = work / "build.log"
    with build.open("w") as stream:
        subprocess.run(["verilator", "--binary", "--timing", "-Wno-TIMESCALEMOD", "--top-module", SIM,
                        "--Mdir", str(work / "model"), str(rtl), *map(str, fixtures)], stdout=stream,
                       stderr=subprocess.STDOUT, check=True, timeout=180)
    log = work / "simulation.log"
    with log.open("w") as stream:
        subprocess.run([work / "model" / f"V{SIM}"], stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=30)
    return {"verilator": version, "fixture_sha256": {p.name: file_sha(p) for p in fixtures},
            "build_log_sha256": file_sha(build), "simulation_log_sha256": file_sha(log), **replay(log.read_text())}


def execute(out, official, formal):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {RTL: PIN}
    summary = {"status": "failed", "scope": SCOPE, "upstream_commit": COMMIT, "official_git_blobs": pins,
               "parameters": [{"ADDR_WIDTH": 6, "DATA_WIDTH": 32, "FPU": fpu, "ZFINX": zfinx}
                              for fpu, zfinx in PROFILES]}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry)
        rtl, = sources(official, pins)
        if formal:
            summary["assumptions"] = ASSUMPTIONS
            summary["tasks"] = prove(work, rtl)
        else:
            summary["simulation"] = simulate(work, rtl)
        sources(official, pins)
        if official.parent == work:
            verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        path = work / "summary.json"
        path.write_text(json.dumps(summary, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None, args.formal)
