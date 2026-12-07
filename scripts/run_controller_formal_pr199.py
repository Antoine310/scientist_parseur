"""Verify sampling, hold and reset on an explicit pin profile of the official controller."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, PKG, blob_bytes, materialize
from scripts.oracle_controller_formal_pr199 import cover_transition, verify_counterexample, verify_profile
from scripts.oracle_writer_inventory_pr195 import CONTROLLER
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_reset_formal_pr48 import FIXTURES, task

ROOT = Path(__file__).resolve().parents[1]
PROBE = "controller_nba_probe_pr199"
PROPERTY = "controller_nba_properties_pr199"


def sources(root, pins):
    files = [root / name for name in pins]
    for path, digest in zip(files, pins.values(), strict=True):
        if blob_bytes(path.read_bytes()) != digest:
            raise ValueError(f"official Git blob mismatch: {path.name}")
    return files


def execute(out, official=None):
    out = out.resolve()
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    if ("official_sources" in out.parts or out.is_relative_to(upstream) or upstream.is_relative_to(out)
            or official is not None and (out.is_relative_to(official) or official.is_relative_to(out))):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    if official is None:
        run(ROOT, install=True, entries=[entry])
        official = work / "official_sources"
        materialize(upstream, official, entry)
    pins = {PKG: entry["blobs"][PKG], CONTROLLER: EXTRA_BLOBS[CONTROLLER]}
    rtl = sources(official, pins)
    fixture = [FIXTURES / f"{stem}.sv" for stem in (PROBE, PROPERTY)]
    profile = verify_profile(rtl[1].read_text(), fixture[0].read_text())
    plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
    summary = {"status": "failed", "scope": "pinned_controller_register_explicit_pin_profile",
               "upstream_commit": COMMIT, "official_git_blobs": pins,
               "parameters": {"COREV_CLUSTER": 0, "COREV_PULP": 0, "FPU": 0},
               "initial_assumption": "reset_asserted", "cpu_reachability": "not_proven",
               "profile": profile, "tasks": {}}
    try:
        for mode, suffix, expected in (("prove", "", "passed"), ("cover", "", "passed"),
                                       ("bmc", "_mutant", "expected_counterexample")):
            result = task(work / mode, [*rtl, *fixture], PROPERTY + suffix, mode, plugin=plugin, slang_top=PROBE)
            summary["tasks"][mode] = result
            assert result["status"] == expected
            log = (work / mode / "work/model/design.log").read_text()
            assert "Warning: input port " not in log and "is used but has no driver" not in log
            if mode == "cover":
                traces = result["traces"]
                labels = [cover_transition((work / mode / trace).read_text()) for trace in traces]
                assert len(labels) == len(set(labels)) == 3
                result["transitions"] = dict(zip(traces, labels, strict=True))
            if mode == "bmc":
                trace, = result["traces"]
                verify_counterexample((work / mode / trace).read_text())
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
