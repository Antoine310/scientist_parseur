"""Reconcile and query the writer-pair catalogue after FLUSH_WB."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_pair_catalog import refresh_writer_pair_catalog
from scripts.oracle_writer_pair_refresh_pr190 import verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_pair_query_pr188 import execute as replay_queries

ROOT = Path(__file__).resolve().parents[1]


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}
    summary_path = run / "summary.json"
    try:
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        previous_path, = (reports_root / "pr187").glob("run-*/summary.json")
        nested_path, = (reports_root / "pr189").glob("run-*/summary.json")
        old_cases, new_cases = load(previous_path)["cases"], load(nested_path)["cases"]
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, context_digest = sibling_case(reports_root, 178, design, hashes)
            previous, previous_digest = sibling_case(reports_root, 187, design, hashes)
            nested, nested_digest = sibling_case(reports_root, 189, design, hashes)
            assert old_cases[design]["pr178_detail_sha256"] == new_cases[design]["pr178_detail_sha256"] == context_digest
            assert new_cases[design]["pr187_detail_sha256"] == previous_digest
            result = refresh_writer_pair_catalog(previous, nested)
            checked = verify(design, context, previous, nested, result)
            report = run / f"{design}.writer-pair-catalog.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr181_detail_sha256": old_cases[design]["pr181_detail_sha256"],
                "pr187_detail_sha256": previous_digest,
                "semantic_detail_sha256": {**old_cases[design]["semantic_detail_sha256"], "189": nested_digest},
                **checked,
            }
        summary["status"] = "passed"
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="queries-", dir=run) as queries:
            query_path = replay_queries(Path(queries), summary_path, reference, core_open=78, core_qualified=38)
            (run / "query-results.json").write_bytes(query_path.read_bytes())
    except Exception:
        summary["status"] = "failed"
        raise
    finally:
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(summary_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("out", "reference", "reports-root"):
        parser.add_argument("--" + flag, required=True, type=Path)
    args = parser.parse_args()
    execute(args.out, args.reference.resolve(), args.reports_root.resolve())
