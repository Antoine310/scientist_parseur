"""Build a provenance-bound writer-pair evidence catalogue."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_pair_catalog import STAGES, build_writer_pair_catalog
from scripts.oracle_writer_pair_catalog_pr187 import verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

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
    try:
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        summaries = {}
        for number in (181, *STAGES):
            summary_path, = (reports_root / f"pr{number}").glob("run-*/summary.json")
            summaries[number] = load(summary_path)["cases"]
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, context_digest = sibling_case(reports_root, 178, design, hashes)
            structural, structure_digest = sibling_case(reports_root, 181, design, hashes)
            assert summaries[181][design]["pr178_detail_sha256"] == context_digest
            reports, digests = {}, {}
            prior_number, prior_digest = 181, structure_digest
            for number in STAGES:
                reports[number], digest = sibling_case(reports_root, number, design, hashes)
                case = summaries[number][design]
                assert case[f"pr{prior_number}_detail_sha256"] == prior_digest
                assert case["pr178_detail_sha256"] == context_digest
                digests[str(number)] = digest
                prior_number, prior_digest = number, digest
            result = build_writer_pair_catalog(structural, reports)
            checked = verify(design, context, structural, reports, result)
            report = run / f"{design}.writer-pair-catalog.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr181_detail_sha256": structure_digest,
                "semantic_detail_sha256": digests, **checked,
            }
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
