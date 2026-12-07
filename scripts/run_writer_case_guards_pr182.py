"""Reconcile local binary writer guards and observe the pinned controller."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_case_guards import audit_writer_case_guards
from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, PKG, blob_bytes
from scripts.oracle_writer_case_guards_pr182 import expected_observations, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/writer_case_probe_pr182.sv"
CONTROLLER = "rtl/cv32e40p_controller.sv"


def verify_observations(log):
    readings = []
    for line in log.splitlines():
        if line.startswith("RESULT "):
            match = re.fullmatch(r"RESULT ([0-9]+) ([0-9]+) ([0-9]+)", line)
            assert match is not None
            readings.append(tuple(map(int, match.groups())))
    assert [(drive, observed) for drive, observed, _ in readings] == [(i, i) for i in range(32)]
    expected = expected_observations()
    assert {drive: final for drive, _, final in readings if drive in expected} == expected
    return {"stimuli": len(readings), "selector_checks": len(readings),
            "next_state_checks": len(expected), "readings": readings}


def simulate(run, official, *, arguments=(), parameters=(), verify_log=verify_observations):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    assert entry["commit"] == COMMIT
    pins = {PKG: entry["blobs"][PKG], CONTROLLER: EXTRA_BLOBS[CONTROLLER]}
    for relative, digest in pins.items():
        assert blob_bytes((official / relative).read_bytes()) == digest
    version = subprocess.check_output(["verilator", "--version"], text=True).strip()
    model = "writer_case_probe_pr182"
    command = ["verilator", "--binary", "--timing", "-Wno-PINMISSING", "-Wno-MULTIDRIVEN", "-Wno-TIMESCALEMOD",
               "--top-module", model, "--Mdir", str(run / "model"),
               *(f"-G{name}={value}" for name, value in parameters),
               str(official / PKG), str(official / CONTROLLER), str(FIXTURE)]
    with (run / "build.log").open("w") as out:
        subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, check=True, timeout=180)
    log = run / "simulation.log"
    with log.open("w") as out:
        subprocess.run([run / "model" / ("V" + model), *arguments], stdout=out, stderr=subprocess.STDOUT, check=True, timeout=30)
    for relative, digest in pins.items():
        assert blob_bytes((official / relative).read_bytes()) == digest
    return {**verify_log(log.read_text()), "verilator": version, "official_git_blobs": pins,
            "fixture_sha256": file_sha(FIXTURE), "simulation_log_sha256": file_sha(log)}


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
            pairs, pair_digest = sibling_case(reports_root, 181, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            result = audit_writer_case_guards(ast, load(folder / "rtl_index.json"), context, pairs)
            checked = verify(design, ast, context, pairs, result)
            report = run / f"{design}.writer-case-guards.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr181_detail_sha256": pair_digest, **checked,
            }
        summary["simulation"] = simulate(run, core / "official_sources")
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
