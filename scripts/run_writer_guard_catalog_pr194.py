"""Build and query the conditional DECODE evidence edition of the pair catalogue."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_pair_guard_evidence import attach_guard_evidence
from scripts.oracle_writer_guard_catalog_pr194 import verify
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
    path = run / "summary.json"
    summary = {"status": "failed", "cases": {}}
    try:
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        numbers = (190, 191, 192, 193)
        receipts = {}
        for n in numbers:
            receipt, = (reports_root / f"pr{n}").glob("run-*/summary.json")
            receipts[n] = load(receipt)["cases"]
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            reports, lineage = {}, {}
            for n in numbers:
                reports[n], lineage[str(n)] = sibling_case(reports_root, n, design, hashes)
                if n != 190:
                    assert receipts[n][design]["pr178_detail_sha256"] == receipts[190][design]["pr178_detail_sha256"]
            for child, parent in ((191, 190), (192, 191), (193, 191), (193, 192)):
                assert receipts[child][design][f"pr{parent}_detail_sha256"] == lineage[str(parent)]
            result = attach_guard_evidence(reports[190], reports[192], reports[193])
            checked = verify(design, reports[190], reports[192], reports[193], result)
            report = run / f"{design}.writer-pair-catalog.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                **receipts[190][design], "detail_file": report.name, "detail_sha256": file_sha(report),
                "guard_detail_sha256": lineage, **checked,
            }
        summary["status"] = "passed"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="queries-", dir=run) as queries:
            query_path = replay_queries(Path(queries), path, reference, core_open=78, core_qualified=38)
            (run / "query-results.json").write_bytes(query_path.read_bytes())
    except Exception:
        summary["status"] = "failed"
        raise
    finally:
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("out", "reference", "reports-root"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference.resolve(), args.reports_root.resolve())
