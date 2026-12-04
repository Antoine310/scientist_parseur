"""Audit a composed writer condition and replay the pinned controller."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_composed_if_guards import audit_writer_composed_if
from scripts.oracle_writer_composed_if_pr186 import physical_observations, verify
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_case_guards_pr182 import ROOT, simulate


def verify_observations(log):
    readings = []
    for line in log.splitlines():
        if line.startswith("COMPOSED "):
            assert re.fullmatch(r"COMPOSED [0-9]+(?: [0-9]+){10}", line) is not None
            readings.append(tuple(map(int, line.split()[1:])))
    assert readings == list(physical_observations())
    return {"stimuli": len(readings), "control_observations": 8 * len(readings),
            "side_effect_observations": len(readings),
            "next_state_checks": len(readings), "readings": readings}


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
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, context_digest = sibling_case(reports_root, 178, design, hashes)
            previous, prior_digest = sibling_case(reports_root, 185, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            result = audit_writer_composed_if(ast, load(folder / "rtl_index.json"), context, previous)
            checked = verify(design, ast, context, previous, result)
            report = run / f"{design}.writer-composed-if.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr185_detail_sha256": prior_digest, **checked,
            }
        summary["simulation"] = simulate(run, core / "official_sources", arguments=("+composed_if_probe",),
                                         verify_log=verify_observations)
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        top = "writer_composed_if_formal_pr186"
        prove(args.out, fixture=ROOT / "tests" / "fixtures" / f"{top}.sv", top=top)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference.resolve(), args.reports_root.resolve())
