"""Verify selected arithmetic shift tables on the pinned core and fixture."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_selected_shift_candidates import audit_omitted_selected_shifts
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_selected_shift_pr149"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
MULT = "cv32e40p_core.ex_stage_i.mult_i"


def verify(report, owner, names, site, refused_site):
    assert report["counts"] == {"sites": 2, "candidates": 1, "refused": 1, "mapped_positions": 64}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    by_site = {(Path(r["source"]["file"]).name, r["source"]["line"]): r for r in report["items"]}
    assert set(by_site) == {site, refused_site}
    assert all(r["historical_flat_assignment_id"] is None for r in by_site.values())
    assert by_site[refused_site]["reason"] == "not_direct_selected_argument"
    row = by_site[site]
    c = row["candidate"]
    assert row["instance"] == owner and row["context"] == "continuous"
    assert [c[k]["signal"] for k in ("source", "amount", "target")] == [f"{owner}.{name}" for name in names]
    assert [c[k]["bits_lsb_first"] for k in ("source", "amount", "target")] == [
        list(range(15, 32)), [0, 1], list(range(16))]
    assert c["signed_intermediate_width"] == 17
    assert [option["amount"] for option in c["choices"]] == list(range(4))
    for option in c["choices"]:
        amount = option["amount"]
        coords = option["source_bits_lsb_first"]
        assert len(coords) == 16 and all(15 <= i <= 31 for i in coords)
        pairs = [(dst, src - 15) for dst, src in enumerate(coords)]
        for field in range(1 << 17):
            output = sum(((field >> src) & 1) << dst for dst, src in pairs)
            signed = field - (1 << 17) * (field >= 1 << 16)
            assert output == (signed // (1 << amount)) % (1 << 16)


def execute(out, reference=None, reports_root=None):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    if reports_root is not None and reference is None:
        raise ValueError("sibling comparison requires the common reference")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}, "sibling_comparison": "not_requested"}

    def case(name, folder, *oracle):
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (json.loads((folder / k).read_text(encoding="utf-8")) for k in INPUTS[1:])
        report, omissions = audit_omitted_selected_shifts(ast, index, graph)
        path = run / f"{name}.omitted-selected-shift.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, *oracle)
        if name == "core" and reports_root is not None:
            summaries = list((reports_root / "pr146").glob("run-*/summary.json"))
            assert len(summaries) == 1
            sibling = json.loads(summaries[0].read_text(encoding="utf-8"))
            detail = summaries[0].parent / sibling["detail_file"]
            assert sibling["status"] == "passed" and sibling["input_sha256"] == hashes
            assert file_sha(detail) == sibling["detail_sha256"]
            assert json.loads(detail.read_text(encoding="utf-8")) == omissions
            summary["sibling_comparison"] = "pr146_exact"
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture", TOP, ("data_i", "shift_i", "result_o"),
             (FIXTURE.name, 6), (FIXTURE.name, 7))
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = json.loads(ref.read_text(encoding="utf-8"))
        assert diag["status"] == "passed"
        case("core", Path(diag["core_reference_report"]).parent / "static",
             MULT, ("dot_short_result", "clpx_shift_i", "clpx_shift_result"),
             ("cv32e40p_mult.sv", 312), ("cv32e40p_mult.sv", 114))
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=304, output_checks=304, numeric_checks_per_case=524288)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR149", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
