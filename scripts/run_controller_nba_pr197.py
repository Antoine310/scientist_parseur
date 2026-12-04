"""Audit link clock and reset to the controller NBA and replay unforced transitions."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.controller_nba import audit_controller_nba
from scripts.oracle_controller_nba_pr197 import EDGES, EVENT_ORDER, HOLDS, verify
from scripts.run_reset_formal_pr48 import task
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_case_guards_pr182 import ROOT, simulate


def verify_observations(log):
    edges = [tuple(map(int, row)) for row in re.findall(r"(?m)^FSM_EDGE (\d+) (\d+) (\d+) (\d+)$", log)]
    holds = [tuple(map(int, row)) for row in re.findall(r"(?m)^FSM_HOLD (\d+) (\d+) (\d+) (\d+)$", log)]
    order = re.findall(r"(?m)^FSM_(EDGE|HOLD) ", log)
    assert tuple(edges) == EDGES and tuple(holds) == HOLDS
    assert tuple(order) == EVENT_ORDER
    return {"clock_edges": len(edges), "edge_free_observations": len(holds), "edges": edges, "holds": holds}


def prove(out):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    fixture = ROOT / "tests" / "fixtures" / "controller_nba_formal_pr197.sv"
    summary = {"status": "failed", "scope": "asynchronous_reset_register_fixture", "tasks": {}}
    try:
        for mode, suffix, expected in (("prove", "", "passed"), ("cover", "", "passed"),
                                       ("bmc", "_mutant", "expected_counterexample")):
            result = task(run / mode, [fixture], fixture.stem + suffix, mode)
            summary["tasks"][mode] = result
            assert result["status"] == expected
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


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
            inventory, inventory_digest = sibling_case(reports_root, 195, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            result = audit_controller_nba(ast, load(folder / "rtl_index.json"), inventory)
            checked = verify(design, ast, result, core / "official_sources")
            report = run / f"{design}.controller-nba.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr195_detail_sha256": inventory_digest, **checked,
            }
        summary["simulation"] = simulate(run, core / "official_sources", arguments=("+fsm_clock_probe",),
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
        prove(args.out)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference.resolve(), args.reports_root.resolve())
