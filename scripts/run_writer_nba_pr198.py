"""Replay modeled last writers against unforced controller clock samples."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_nba_correspondence import correlate
from scripts.oracle_writer_inventory_pr195 import TARGET
from scripts.oracle_writer_nba_pr198 import READS, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_case_guards_pr182 import ROOT, simulate

PROBES = ("no_instruction", "fence", "fence_step", "data_fault", "ecall", "no_instruction")


def observe(log):
    prefix = TARGET.rsplit(".", 1)[0] + "."
    samples = []
    for m in re.finditer(r"(?m)^WRITER_NBA (\d+) (\d+) (\d+) (\d+) (\d+) ([01]{26})$", log):
        sample, reset, pre_q, pre_d, post_q = map(int, m.groups()[:5])
        assert sample == len(samples) and sample < len(PROBES)
        samples.append({"sample": sample, "probe": PROBES[sample], "reset_n": reset,
                        "pre_q": pre_q, "pre_d": pre_d, "post_q": post_q,
                        "readings": {prefix + n: int(v) for n, v in zip(READS, m.group(6), strict=True)}})
    assert len(samples) == len(PROBES)
    return {"samples": samples}


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}
    try:
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        summary["simulation"] = simulate(run, core / "official_sources", arguments=("+writer_nba_probe",),
                                         verify_log=observe)
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            last, last_digest = sibling_case(reports_root, 196, design, hashes)
            register, register_digest = sibling_case(reports_root, 197, design, hashes)
            if design == "core":
                samples = summary["simulation"]["samples"]
                result = correlate(last, register, samples)
                checked = verify(read_ast(folder / INPUTS[0]), result, samples)
            else:
                assert last["items"] == register["items"] == []
                result = {"scope": "exact_direct_writer_to_local_nba_observation", "items": []}
                checked = {"matched": 0, "refused": 0}
            report = run / f"{design}.writer-nba.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr196_detail_sha256": last_digest, "pr197_detail_sha256": register_digest, **checked,
            }
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "reference", "reports-root"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    execute(args.out, args.reference.resolve(), args.reports_root.resolve())
