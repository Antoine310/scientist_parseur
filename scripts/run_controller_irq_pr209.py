"""Prove IRQ qualification, encoding and sampling on the pinned controller module."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from scripts.cv32e40p_pr63 import COMMIT, PKG, materialize
from scripts.cv32e40p_pr65 import CORE_PINS
from scripts.oracle_controller_irq_pr209 import TOP, cover_case, mutant_case, source_oracle
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_reset_formal_pr48 import FIXTURES, task

PROBE = "cv32e40p_irq_probe_pr209"
RTL = "rtl/cv32e40p_int_controller.sv"


def execute(out, official=None):
    out = out.resolve()
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(tree) or tree.is_relative_to(out) for tree in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {PKG: entry["blobs"][PKG], RTL: CORE_PINS[RTL]}
    summary = {"status": "failed", "scope": "pinned_interrupt_controller_nonsecure_profile",
               "upstream_commit": COMMIT, "official_git_blobs": pins, "parameters": {"PULP_SECURE": 0},
               "assumptions": ["reset_asserted_initially", "clock_stable_when_reset_changes"],
               "cpu_reachability": "not_proven", "tasks": {}}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry, additional_pins={RTL: pins[RTL]})
        rtl = sources(official, pins)
        source_oracle(rtl[0].read_text())
        bench = [FIXTURES / f"{stem}.sv" for stem in (PROBE, TOP)]
        plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
        for key, mode in (("prove", "prove"), ("cover", "cover"), ("mask", "bmc"), ("priority", "bmc")):
            directory = work / key
            top = TOP if mode != "bmc" else f"{TOP}_{key}"
            result = task(directory, [*rtl, *bench], top, mode, plugin=plugin, slang_top=PROBE)
            summary["tasks"][key] = result
            assert result["status"] == ("expected_counterexample" if mode == "bmc" else "passed")
            design = (directory / "work/model/design.log").read_text()
            assert "Warning: input port " not in design and "is used but has no driver" not in design
            if mode == "cover":
                result["witnesses"] = {p: cover_case((directory / p).read_text()) for p in result["traces"]}
                assert len(result["witnesses"]) == len(set(result["witnesses"].values())) == 3
            if mode == "bmc":
                trace, = result["traces"]
                result["first_violation"] = mutant_case((directory / trace).read_text(), key)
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
    args = parser.parse_args()
    execute(args.out, args.source_root.resolve() if args.source_root else None)
