"""Reconcile exhaustive fixed-read FLUSH_WB sequences with archived final values."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_local_last import evaluate_local_last
from scripts.oracle_writer_inventory_pr195 import TARGET
from scripts.oracle_writer_last_flush_pr200 import LABELS, STIMULI, verify, verify_observations
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
TOP = "writer_flush_last_pr200"


def probes():
    for pattern in range(256):
        labels = {n: pattern >> i & 1 for i, n in enumerate(LABELS)}
        for mask in range(64):
            yield str(pattern * 64 + mask), labels | {n: mask >> i & 1 for i, n in enumerate(STIMULI)}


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
            parents = {n: sibling_case(reports_root, n, design, hashes) for n in (178, 189, 194, 195)}
            context, earlier, pairs, inventory = [v for v, _ in parents.values()]
            if design == "core":
                assert earlier["qualified"] == 16
                ast = read_ast(folder / INPUTS[0])
                model = evaluate_local_last(ast, load(folder / "rtl_index.json"), context, inventory,
                                            pairs, TARGET, 9, probes(), {})
                stats = verify(ast, context, model)
                model.pop("items")
                report = {**model, "matrix": stats}
            else:
                assert not any([context["targets"], earlier["items"], pairs["items"], inventory["items"]])
                stats = {"modeled": 0, "refused": 0, "last_writers": []}
                report = {"scope": "direct_blocking_last_writer_for_supplied_case_probes", "matrix": stats}
            path = run / f"{design}.flush-wb-last-writer.json"
            path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": path.name, "detail_sha256": file_sha(path),
                **{f"pr{n}_detail_sha256": digest for n, (_, digest) in parents.items()},
                **{key: v for key, v in stats.items() if key != "traces"},
            }
        source, = (reports_root / "pr189").glob("run-*/summary.json")
        previous = load(source)
        log = source.parent / "simulation.log"
        assert previous["status"] == "passed" and file_sha(log) == previous["simulation"]["simulation_log_sha256"]
        rows = [list(map(int, row.split()[1:])) for row in log.read_text().splitlines() if row.startswith("FLUSH_WB ")]
        assert rows == previous["simulation"]["readings"]
        summary["rtl_correspondence"] = {
            "summary_sha256": file_sha(source), "log_sha256": file_sha(log), **verify_observations(rows),
        }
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
        prove(args.out, fixture=ROOT / "tests" / "fixtures" / (TOP + ".sv"), top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference.resolve(), args.reports_root.resolve())
