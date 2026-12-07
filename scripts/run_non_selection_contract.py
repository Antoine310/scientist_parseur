"""Common replay for new non-selection contracts on the exact previous residual."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_residuals import reconcile
from scripts.oracle_non_selection_literal_mux_pr168 import residual
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]


def execute(out, reference, reports_root, *, pr, stem, audit, verify, vectors, checks, prior_contracts=None):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    top = f"non_selection_{stem}_pr{pr}"
    fixture = ROOT / "tests" / "fixtures" / f"{top}.sv"
    summary = {"status": "failed", "cases": {}}
    prior = tuple(range(157, pr) if prior_contracts is None else prior_contracts)

    def case(name, folder):
        hashes = {key: file_sha(folder / key) for key in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index = load(folder / INPUTS[1])
        lineage = {}
        if name == "fixture":
            inventory, _ = audit_non_selection_inventory(ast, index, load(folder / INPUTS[2]))
            rows = inventory["items"]
        else:
            inventory, lineage["156"] = sibling_case(reports_root, 156, name, hashes)
            reports = {}
            for number in prior:
                key = str(number)
                detail, lineage[key] = sibling_case(reports_root, number, name, hashes)
                reports[key] = detail["fills"] if number == 160 else detail
            rows = reconcile(inventory, reports)["items"]
            previous, = (reports_root / f"pr{prior[-1]}").glob("run-*/summary.json")
            assert residual(rows) == load(previous)["cases"][name]["remaining"]
        report = audit(ast, index, rows)
        detail = run / f"{name}.non-selection-{stem.replace('_', '-')}.json"
        detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "sibling_detail_sha256": lineage,
            "detail_file": detail.name, "detail_sha256": file_sha(detail), "counts": report["counts"],
        }
        remaining, comparisons = verify(name, report, rows, ast)
        summary["cases"][name].update(remaining=remaining, numeric_comparisons=comparisons)
        assert hashes == {key: file_sha(folder / key) for key in INPUTS}

    try:
        extract(run / "fixture", top, [fixture])
        case("fixture", run / "fixture")
        reference = reference.resolve()
        diagnostics = load(reference)
        assert diagnostics["status"] == "passed"
        case("alu", reference.parent / "alu")
        case("core", Path(diagnostics["core_reference_report"]).resolve().parent / "static")
        counts, xml = simulate([fixture], top, f"rtlprep.sim_tests.{top}", run / "simulation")
        summary.update(simulation=counts, simulation_xml=str(xml.relative_to(run)))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=vectors, output_checks=checks)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"PR{pr}", summary["status"], "summary:", path)
    return path


def main(*, pr, stem, audit, verify, vectors, checks, prior_contracts=None):
    parser = argparse.ArgumentParser(description=f"Replay and verify non-selection contract #{pr}")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        top = f"non_selection_{stem}_pr{pr}"
        prove(args.out, fixture=ROOT / "tests" / "fixtures" / f"{top}.sv", top=top)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference, args.reports_root, pr=pr, stem=stem,
                audit=audit, verify=verify, vectors=vectors, checks=checks, prior_contracts=prior_contracts)
