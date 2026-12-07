"""Audit exact instance parameter guards and replay two pinned controller configurations."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_parameter_guards import audit_writer_parameter_guards
from scripts.oracle_writer_parameter_guards_pr184 import PROBES, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_case_guards_pr182 import ROOT, simulate


def verify_observations(log, configuration):
    readings = []
    for line in log.splitlines():
        if line.startswith("PARAMETER "):
            assert re.fullmatch(r"PARAMETER [0-9]+(?: [0-9]+){3}", line) is not None
            readings.append(tuple(map(int, line.split()[1:])))
    assert tuple(readings) == tuple((*configuration, *r) for r in PROBES[configuration])
    return {"stimuli": len(readings), "configuration": list(configuration), "readings": readings}


def simulate_configurations(run, official):
    results = {}
    for cluster, pulp in PROBES:
        folder = run / f"cluster{cluster}-pulp{pulp}"
        folder.mkdir()
        results[folder.name] = simulate(
            folder, official, arguments=("+parameter_probe",),
            parameters=(("CLUSTER", cluster), ("PULP", pulp)),
            verify_log=lambda log: verify_observations(log, (cluster, pulp)),
        )
    return results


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
            previous, prior_digest = sibling_case(reports_root, 183, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            result = audit_writer_parameter_guards(ast, load(folder / "rtl_index.json"), context, previous)
            checked = verify(design, ast, context, previous, result)
            report = run / f"{design}.writer-parameter-guards.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr183_detail_sha256": prior_digest, **checked,
            }
        summary["simulation"] = simulate_configurations(run, core / "official_sources")
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("out", "reference", "reports-root"):
        parser.add_argument("--" + flag, required=True, type=Path)
    args = parser.parse_args()
    execute(args.out, args.reference.resolve(), args.reports_root.resolve())
