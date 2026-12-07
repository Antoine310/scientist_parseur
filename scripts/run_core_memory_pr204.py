"""Reuse the pinned whole-core simulator for a word-memory and BEQ experiment."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.oracle_core_boot_pr203 import NOP, verify_transcript
from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret
from scripts.oracle_core_lanes_pr205 import PROGRAMS as LANE_PROGRAMS, interpret as lanes
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import FIXTURE, ROOT, TOP
from scripts.run_non_selection_literals_pr157 import load


def execute(out, reports_root, *, byte_lanes=False):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    scope = "bounded_whole_core_subword_memory_signatures" if byte_lanes else "bounded_whole_core_word_memory_and_branch_signatures"
    summary = {"status": "failed", "scope": scope,
               "retirement_trace": "not_observed", "formal_proof": "not_performed", "cases": {}}
    try:
        parent, = (reports_root / "pr203").glob("run-*/summary.json")
        previous = load(parent)
        model = parent.parent / "model" / f"V{TOP}"
        assert previous["status"] == "passed" and previous["fixture_sha256"] == file_sha(FIXTURE)
        assert previous["model_sha256"] == file_sha(model)
        summary.update(pr203_summary_sha256=file_sha(parent), model_sha256=previous["model_sha256"])
        programs = LANE_PROGRAMS if byte_lanes else PROGRAMS
        for name, words in programs.items():
            operations, branches = (lanes(words), []) if byte_lanes else interpret(words)
            image = run / f"{name}.hex"
            image.write_text("".join(f"{word:08x}\n" for word in (*words, *([NOP] * (64 - len(words))))))
            for stalled in (False, True):
                mode = "stalled" if stalled else "direct"
                transcript = run / f"{name}-{mode}.log"
                command = [model, f"+image={image}", "+data_memory"] + (["+stall"] if stalled else [])
                if byte_lanes:
                    command.extend(("+byte_lanes", "+finish_addr=58"))
                with transcript.open("w") as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=30)
                summary["cases"][f"{name}-{mode}"] = {
                    "program": image.name, "program_sha256": file_sha(image),
                    "transcript": transcript.name, "transcript_sha256": file_sha(transcript),
                    **({"reference_branches": branches} if not byte_lanes else {}),
                    **verify_transcript(transcript.read_text(), words, stalled, data_transactions=operations),
                }
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "reports-root"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--byte-lanes", action="store_true")
    args = parser.parse_args()
    execute(args.out, args.reports_root.resolve(), byte_lanes=args.byte_lanes)
