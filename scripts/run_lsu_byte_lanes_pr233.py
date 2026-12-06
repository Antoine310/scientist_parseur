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
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_forwarding_priority_pr223 import record
from scripts.run_reset_formal_pr48 import FIXTURES

TOP = "lsu_byte_lanes_pr233"
SCOPE = "pinned_lsu_obi_combinational_byte_mapping"
PINS = {name: CORE_PINS[name] for name in ("rtl/cv32e40p_obi_interface.sv", "rtl/cv32e40p_load_store_unit.sv")}


def execute(out, official):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": SCOPE, "upstream_commit": COMMIT, "official_git_blobs": PINS,
               "parameters": {"PULP_OBI": 0, "TRANS_STABLE": 1}, "reachability": "not_proven"}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry, additional_pins=PINS)
        rtl = sources(official, PINS)
        inputs = [*rtl, FIXTURES / f"{TOP}.sv"]
        for path in inputs:
            copyfile(path, work / path.name)
        names = " ".join(path.name for path in inputs)
        available = "No such command" not in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
        plugin = "" if available else "plugin -i slang; "
        for mutant in (0, 1):
            command = (f"{plugin}read_slang --top {TOP} -G MUTATE_SECOND_MASK={mutant} {names}; flatten; opt_clean; sat "
                       + ("" if mutant else "-verify ") + "-prove match 1 -show base -show displacement -show control -show observed_mask")
            log = record(["yosys", "-p", command], work, "mutant.log" if mutant else "proof.log")
            if mutant:
                summary["mutant"] = witness(log)
            else:
                assert "SAT proof finished - no model found: SUCCESS!" in log
                summary["proof"] = "unsat_mismatch"
        summary["files"] = {p.name: file_sha(p) for p in sorted(work.iterdir()) if p.is_file()}
        sources(official, PINS)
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
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None)
