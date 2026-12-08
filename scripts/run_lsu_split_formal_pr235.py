"""Prove serial split-load assembly with symbolic data and response waits."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from scripts.cv32e40p_pr63 import COMMIT, materialize
from scripts.oracle_lsu_split_formal_pr235 import LABELS, MUTANT, OFFSET_LABELS, PROBE, TOP, witness
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_lsu_byte_lanes_pr233 import PINS
from scripts.run_reset_formal_pr48 import FIXTURES, task

SCOPE = "pinned_lsu_serial_split_load_assembly"
PROFILES = ["LW", "LH", "LHU"]
ASSUMPTIONS = ["initial_reset_asserted", "clock_stable_when_reset_changes", "offset_three",
               "two_grants_and_two_ordered_separate_responses", "no_bus_error"]
DEPTH = 14
OVERLAP_SCOPE = "pinned_lsu_overlapped_split_load_assembly"
OVERLAP_ASSUMPTIONS = [*ASSUMPTIONS[:3], "two_ordered_responses_with_optional_concurrent_second_grant", ASSUMPTIONS[-1]]

OFFSETS_SCOPE = "pinned_lsu_split_load_all_word_offsets"
OFFSETS_ASSUMPTIONS = [*OVERLAP_ASSUMPTIONS[:2], "word_offsets_one_to_three_or_halfword_offset_three",
                       *OVERLAP_ASSUMPTIONS[3:]]
VARIANTS = {"serial": (SCOPE, ASSUMPTIONS, set(LABELS)), "overlap": (OVERLAP_SCOPE, OVERLAP_ASSUMPTIONS, set(LABELS)),
            "offsets": (OFFSETS_SCOPE, OFFSETS_ASSUMPTIONS, OFFSET_LABELS)}


def execute(out, official, *, variant="serial"):
    scope, assumptions, labels = VARIANTS[variant]
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    trees = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in trees):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": scope, "upstream_commit": COMMIT, "official_git_blobs": PINS,
               "parameters": {"PULP_OBI": 0, "TRANS_STABLE": 1}, "profiles": PROFILES,
               "assumptions": assumptions, "tasks": {}}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry, additional_pins=PINS)
        rtl = sources(official, PINS)
        fixture = [FIXTURES / f"{name}.sv" for name in (PROBE, TOP)]
        plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
        for mode in ("prove", "cover", "bmc"):
            directory = work / mode
            negative = mode == "bmc"
            top = TOP + ("_" + variant if variant != "serial" else "") + ("_mutant" if negative else "")
            result = task(directory, [*rtl, *fixture], top, mode, plugin=plugin, slang_top=PROBE, depth=DEPTH)
            summary["tasks"][mode] = result
            assert result["status"] == ("expected_counterexample" if negative else "passed"), result
            design = (directory / "work/model/design.log").read_text()
            assert "Warning: input port " not in design and "is used but has no driver" not in design
            if mode != "prove":
                evidence = {path: witness((directory / path).read_text(), negative, variant=variant) for path in result["traces"]}
                assert {r["label"] for r in evidence.values()} == ({MUTANT} if negative else labels)
                assert len(evidence) == (1 if negative else len(labels))
                result["witnesses"] = evidence
        sources(official, PINS)
        if official.parent == work:
            verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        output = work / "summary.json"
        output.write_text(json.dumps(summary, indent=2) + "\n")
        print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--overlap", dest="variant", action="store_const", const="overlap")
    group.add_argument("--offsets", dest="variant", action="store_const", const="offsets")
    parser.set_defaults(variant="serial")
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None, variant=args.variant)
