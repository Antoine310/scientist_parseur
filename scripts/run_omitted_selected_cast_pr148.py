"""Verify fixed selected casts on a fresh fixture and the pinned core."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_selected_cast_candidates import audit_omitted_selected_casts
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_selected_cast_pr148"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
CORE = {
    ("cv32e40p_id_stage.sv", 661): ("cv32e40p_core.id_stage_i", "operand_b_fw_id", "operand_b", False),
    ("cv32e40p_mult.sv", 302): ("cv32e40p_core.ex_stage_i.mult_i", "dot_short_op_b", "dot_short_op_b_ext", True),
}
FIXTURE_EXPECTED = {
    (FIXTURE.name, 9): (TOP, "word_i", "unsigned_o", False),
    (FIXTURE.name, 11): (TOP, "bank_i", "signed_o", True),
}
CORE_REFUSALS = {("cv32e40p_mult.sv", line) for line in (108, 114, 271, 305, 312)}


def verify(report, expected, refused):
    sites = {}
    for row in report["items"]:
        site = (Path(row["source"]["file"]).name, row["source"]["line"])
        assert site not in sites and row["historical_flat_assignment_id"] is None
        sites[site] = row
    assert set(sites) == set(expected) | refused, set(sites)
    assert report["counts"] == {"sites": 2 + len(refused), "candidates": 2,
                                "refused": len(refused), "pairs": 37, "local_zero_bits": 27}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert all(sites[site]["reason"] == "not_direct_signedness_call"
               and "candidate" not in sites[site] for site in refused)
    for site, (owner, source, target, signed) in expected.items():
        row = sites[site]
        result = row["candidate"]
        assert row["instance"] == owner
        assert result["source"]["signal"] == f"{owner}.{source}"
        assert result["target"]["signal"] == f"{owner}.{target}"
        assert result["source"]["outer_packed_indices"] == ([1] if signed else [])
        assert result["operation"] == ("$signed" if signed else "$unsigned")
        # The numeric oracle and the coordinate oracle are separate from
        # the generic conversion-stage composer in the producer.
        mapped = list(range(17)) + [16] * 15 if signed else list(range(5))
        assert result["pairs"] == [{"target_bit": dst, "source_bit": src}
                                   for dst, src in enumerate(mapped)]
        assert result["zero_fill_bits"] == ([] if signed else list(range(5, 32)))
        assert [x["mode"] for x in result["conversion_stages"]] == (
            ["sign_extend", "same_width"] if signed else ["zero_extend"])
        pairs = [(p["source_bit"], p["target_bit"]) for p in result["pairs"]]
        inputs = range(1 << (17 if signed else 5))
        for value in inputs:
            reconstructed = sum(((value >> src) & 1) << dst for src, dst in pairs)
            oracle = (value - (1 << 17) * (value >= 1 << 16)) % (1 << 32) if signed else value
            assert reconstructed == oracle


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

    def case(name, folder, expected, refused):
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (json.loads((folder / k).read_text(encoding="utf-8")) for k in INPUTS[1:])
        report, omissions = audit_omitted_selected_casts(ast, index, graph)
        path = run / f"{name}.omitted-selected-casts.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, expected, refused)
        if name == "core" and reports_root is not None:
            refs = list((reports_root / "pr146").glob("run-*/summary.json"))
            assert len(refs) == 1
            sibling = json.loads(refs[0].read_text(encoding="utf-8"))
            detail = refs[0].parent / sibling["detail_file"]
            assert sibling["status"] == "passed" and sibling["input_sha256"] == hashes
            assert file_sha(detail) == sibling["detail_sha256"]
            assert json.loads(detail.read_text(encoding="utf-8")) == omissions
            summary["sibling_comparison"] = "pr146_exact"
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture", FIXTURE_EXPECTED, {(FIXTURE.name, 12)})
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = json.loads(ref.read_text(encoding="utf-8"))
        assert diag["status"] == "passed"
        case("core", Path(diag["core_reference_report"]).parent / "static", CORE, CORE_REFUSALS)
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=1024, output_checks=2048, numeric_checks_per_case=131104)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR148", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
