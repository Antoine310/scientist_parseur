"""Replay a small ISA-derived signature on the official whole-core simulation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS
from scripts.cv32e40p_pr65 import CLOCK_GATE, CONFIG, CORE_PINS, MANIFEST, check_manifest
from scripts.oracle_core_boot_pr203 import NOP, PROGRAMS, verify_transcript
from scripts.rtl_fixtures import load_lock
from scripts.run_controller_formal_pr199 import sources
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
TOP = "cv32e40p_core_boot_pr203"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"


def execute(out, official):
    out, official = out.resolve(), official.resolve()
    if ("official_sources" in out.parts or out.is_relative_to(official) or official.is_relative_to(out)
            or any(out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock())):
        raise ValueError("output must be disjoint from official RTL")
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    assert entry["commit"] == COMMIT
    expected = {**entry["blobs"], **EXTRA_BLOBS, **CORE_PINS}
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": "bounded_whole_core_boot_and_store_signature",
               "upstream_commit": COMMIT, "configuration": CONFIG, "clock_gate_simulation_model": CLOCK_GATE,
               "fixture_sha256": file_sha(FIXTURE), "isa_scope": ["ADDI", "ADD", "SW", "terminal JAL x0,0"],
               "retirement_trace": "not_observed", "formal_proof": "not_performed", "cases": {}}
    try:
        order = check_manifest((official / MANIFEST).read_text())
        assert set(order) | {MANIFEST} == expected.keys()
        rtl = sources(official, {n: expected[n] for n in order})
        sources(official, {MANIFEST: expected[MANIFEST]})
        summary["official_git_blobs"] = expected
        summary["source_compile_order"] = order
        version = subprocess.check_output(["verilator", "--version"], text=True).strip()
        assert version.startswith("Verilator 5.040 ")
        summary["verilator"] = version
        command = ["verilator", "--binary", "--timing", "-j", "2", "-Wno-fatal", "--top-module", TOP,
                   "--Mdir", str(run / "model"), f"-I{official}/rtl/include", *map(str, rtl), str(FIXTURE)]
        build = run / "build.log"
        with build.open("w") as stream:
            subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=180)
        warnings = Counter(re.findall(r"(?m)^%Warning-([A-Z0-9_]+):", build.read_text()))
        assert not warnings["PINMISSING"]
        summary["model_sha256"] = file_sha(run / "model" / f"V{TOP}")
        summary["build_log_sha256"] = file_sha(build)
        summary["warning_categories"] = dict(sorted(warnings.items()))
        for name, words in PROGRAMS.items():
            image = run / f"{name}.hex"
            image.write_text("".join(f"{word:08x}\n" for word in (*words, *([NOP] * (64 - len(words))))))
            for stalled in (False, True):
                mode = "stalled" if stalled else "direct"
                transcript = run / f"{name}-{mode}.log"
                command = [run / "model" / f"V{TOP}", f"+image={image}"] + (["+stall"] if stalled else [])
                with transcript.open("w") as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=30)
                summary["cases"][f"{name}-{mode}"] = {
                    "program": image.name, "program_sha256": file_sha(image),
                    "transcript": transcript.name, "transcript_sha256": file_sha(transcript),
                    **verify_transcript(transcript.read_text(), words, stalled),
                }
        sources(official, expected)
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--reference", type=Path)
    group.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    if args.reference is not None:
        diagnostic = load(args.reference)
        assert diagnostic["status"] == "passed"
        official = Path(diagnostic["core_reference_report"]).resolve().parent / "official_sources"
    else:
        official = args.source_root
    execute(args.out, official)
