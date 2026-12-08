"""Prove combinational lanes and output alignment on the pinned LSU and OBI modules."""
import argparse
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, materialize
from scripts.cv32e40p_pr65 import CORE_PINS
from scripts.oracle_lsu_byte_lanes_pr233 import witness
from scripts.oracle_lsu_error_boundary_pr239 import core_boundary, witness as error_witness
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_forwarding_priority_pr223 import record
from scripts.run_reset_formal_pr48 import FIXTURES

TOP = "lsu_byte_lanes_pr233"
SCOPE = "pinned_lsu_obi_combinational_byte_mapping"
ERROR_SCOPE = "pinned_core_lsu_local_error_boundary"
ERROR_TOP = "lsu_error_boundary_pr239"
CORE = "rtl/cv32e40p_core.sv"
PINS = {name: CORE_PINS[name] for name in ("rtl/cv32e40p_obi_interface.sv", "rtl/cv32e40p_load_store_unit.sv")}


def execute(out, official, *, errors=False):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {**PINS, **({CORE: CORE_PINS[CORE]} if errors else {})}
    top = ERROR_TOP if errors else TOP
    summary = {"status": "failed", "scope": ERROR_SCOPE if errors else SCOPE,
               "upstream_commit": COMMIT, "official_git_blobs": pins,
               "parameters": {"PULP_OBI": 0, "TRANS_STABLE": 1}, "reachability": "not_proven"}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry, additional_pins=pins)
        rtl = sources(official, PINS)
        inputs = [*rtl, FIXTURES / f"{top}.sv"]
        if errors:
            core, = sources(official, {CORE: pins[CORE]})
            summary["core_boundary"] = core_boundary(core.read_text())
        for path in inputs:
            copyfile(path, work / path.name)
        names = " ".join(path.name for path in inputs)
        available = "No such command" not in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
        plugin = "" if available else "plugin -i slang; "
        parameter = "MUTATE_RESPONSE_QUALIFICATION" if errors else "MUTATE_SECOND_MASK"
        signals = "control observed" if errors else "base displacement control observed_mask"
        shown = " ".join(f"-show {name}" for name in signals.split())
        for mutant in (0, 1):
            command = (f"{plugin}read_slang --top {top} -G {parameter}={mutant} {names}; flatten; opt_clean; sat "
                       + ("" if mutant else "-verify ") + f"-prove match 1 {shown}")
            log = record(["yosys", "-p", command], work, "mutant.log" if mutant else "proof.log")
            if mutant:
                summary["mutant"] = (error_witness if errors else witness)(log)
            else:
                assert "SAT proof finished - no model found: SUCCESS!" in log
                summary["proof"] = "unsat_mismatch"
        summary["files"] = {p.name: file_sha(p) for p in sorted(work.iterdir()) if p.is_file()}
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
    parser.add_argument("--errors", action="store_true")
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None, errors=args.errors)
