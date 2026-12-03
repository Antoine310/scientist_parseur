"""Verify signed sum models against fixed coordinates and an integer oracle."""
import argparse
from itertools import product
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_selected_sum_candidates import audit_omitted_selected_sums
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_selected_sum_pr150"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
MULT = "cv32e40p_core.ex_stage_i.mult_i"


def verify(report, owner, char_site, short_site, refused, names):
    sites = {r["source"]["line"]: r for r in report["items"]}
    assert set(sites) == {char_site, short_site} | refused
    assert report["counts"] == {"sites": 2 + len(refused), "candidates": 2, "refused": len(refused),
                                "mapped_positions": 259}
    assert all(r["historical_flat_assignment_id"] is None for r in sites.values())
    assert all(sites[i]["reason"] == "unsupported_sum_node" for i in refused)
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    char_target, char_data, char_c, short_target, short_data, short_c = names
    count = 0
    for line, target, bank, addend, width, n, field_width in (
        (char_site, char_target, char_data, char_c, 32, 4, 18),
        (short_site, short_target, short_data, short_c, 33, 2, 32),
    ):
        row = sites[line]
        c = row["candidate"]
        assert row["instance"] == owner and row["context"] == "continuous"
        assert c["width"] == width and c["modulus"] == 2 ** width
        assert c["target"]["signal"] == f"{owner}.{target}"
        assert c["target"]["bits_lsb_first"] == list(range(width))
        widths = [field_width] * n + [32]
        assert [(t["source"]["signal"], t["source"]["outer_packed_indices"], t["width"]) for t in c["terms"]] == (
            [(f"{owner}.{bank}", [i], field_width) for i in range(n)] + [(f"{owner}.{addend}", [], 32)])
        coords = [t["source_bits_lsb_first"] for t in c["terms"]]
        assert coords == [[min(i, w - 1) for i in range(width)] for w in widths]
        boundary = [(0, 1, (1 << (w - 1)) - 1, 1 << (w - 1), (1 << w) - 1) for w in widths]
        for values in product(*boundary):
            rhs = sum(sum(((x >> src) & 1) << dst for dst, src in enumerate(indices))
                      for x, indices in zip(values, coords))
            oracle = sum(x if x < 2 ** (w - 1) else x - 2 ** w for x, w in zip(values, widths))
            assert rhs % (1 << width) == oracle % (1 << width)
            count += 1
    return count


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
        report, omissions = audit_omitted_selected_sums(ast, index, graph)
        path = run / f"{name}.omitted-selected-sums.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        assert verify(report, *oracle) == 3250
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
        case("fixture", run / "fixture", TOP, 8, 10, {11},
             ("char_o", "chars_i", "c_i", "short_o", "shorts_i", "c_i"))
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = json.loads(ref.read_text(encoding="utf-8"))
        assert diag["status"] == "passed"
        case("core", Path(diag["core_reference_report"]).parent / "static", MULT, 271, 305, set(),
             ("dot_char_result", "dot_char_mul", "dot_op_c_i", "dot_short_result", "dot_short_mul", "accumulator"))
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=512, output_checks=1024, numeric_checks_per_case=3250)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR150", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
