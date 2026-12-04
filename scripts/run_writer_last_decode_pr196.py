"""Reconcile local DECODE write sequences and prior pinned RTL observations."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_local_last import evaluate_local_last
from scripts.oracle_writer_inventory_pr195 import TARGET
from scripts.oracle_writer_last_decode_pr196 import BASE, PROBES, verify, verify_rtl_correspondence
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
TOP = "writer_local_last_formal_pr196"


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    path = run / "summary.json"
    summary = {"status": "failed", "cases": {}}
    try:
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, context_digest = sibling_case(reports_root, 178, design, hashes)
            catalogue, catalogue_digest = sibling_case(reports_root, 194, design, hashes)
            inventory, inventory_digest = sibling_case(reports_root, 195, design, hashes)
            if design == "core":
                ast = read_ast(folder / INPUTS[0])
                probes = [(name, overrides) for name, overrides, _ in PROBES]
                probes.append(("overlapping_labels", {"ecall_insn_i": 1, "mret_insn_i": 1}))
                report = evaluate_local_last(ast, load(folder / "rtl_index.json"), context, inventory,
                                             catalogue, TARGET, 5, probes, BASE)
                checked = verify(ast, context, report)
            else:
                assert not inventory["items"] and not context["targets"] and not catalogue["items"]
                report = {"scope": "direct_blocking_last_writer_for_supplied_case_probes", "items": []}
                checked = {"model_scenarios": 0, "last_writers": 0}
            detail = run / f"{design}.writer-local-last.json"
            detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": detail.name, "detail_sha256": file_sha(detail),
                "pr178_detail_sha256": context_digest, "pr194_detail_sha256": catalogue_digest,
                "pr195_detail_sha256": inventory_digest, **checked,
            }
        observations, fingerprints = {}, {}
        for n in (192, 193):
            report, = (reports_root / f"pr{n}").glob("run-*/summary.json")
            sim = load(report)
            assert sim["status"] == "passed"
            log = report.parent / "simulation.log"
            assert file_sha(log) == sim["simulation"]["simulation_log_sha256"]
            observations[n] = sim["simulation"]["readings"]
            fingerprints[str(n)] = {"log_sha256": file_sha(log), "summary_sha256": file_sha(report)}
        summary["rtl_correspondence"] = {
            "scope": "comparison_of_previous_final_values_only",
            "source_observations": fingerprints, "comparisons": verify_rtl_correspondence(observations),
        }
        summary["status"] = "passed"
    finally:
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
        prove(args.out, fixture=ROOT / "tests" / "fixtures" / (TOP + ".sv"), top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference.resolve(), args.reports_root.resolve())
