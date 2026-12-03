"""Verify direct copy candidates against frozen corpus and fixture oracles."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_copy_candidates import audit_non_selection_copies
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_copies_pr158"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Independent traversal of declared names, the corpus AST and census in PR156.
EXPECTED = {
    "alu": (43, 37, 6, 867, "406d8c5b6df7e6a6366ed49a0504922913139ae3f321d70b3a48ad3b597b69f1"),
    "core": (1061, 384, 677, 6702, "82b1c1c0bd954c27dabf9296dcf457a2f56559eabd58ccf4a082cc7601d37799"),
}
FIXTURE_VALUES = {9: ("data", "direct", 4, 11, False), 12: ("data", "sampled", 4, 11, True)}


def verify(report, inventory, ast, design):
    remaining = {r["ast_path"]: r for r in inventory["items"] if r["non_conversion_kind"] == "NamedValue"}
    mapped = []
    fixture = {}
    for row in report["items"]:
        path = row["ast_path"]
        assert {k: v for k, v in row.items() if k not in ("candidate", "reason")} == remaining.pop(path)
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            if design == "fixture":
                assert row["source"]["line"] == 10 and row["reason"] == "not_direct_named_copy"
            continue
        result = row["candidate"]
        n = dereference(ast, path)
        source, target = result["source"], result["target"]
        typ = n["type"]
        bounds = re.search(r"\[(\d+):(\d+)\]$", typ)
        hi, lo = (int(bounds[1]), int(bounds[2])) if bounds else (0, 0)
        title = n["right"]["symbol"].split(" ", 1)[1]
        name = n["left"]["symbol"].split(" ", 1)[1]
        assert source["type"] == target["type"] == n["left"]["type"] == n["right"]["type"] == typ
        assert source["signal"].rsplit(".", 1)[1] == title and target["signal"].rsplit(".", 1)[1] == name
        assert source["bits_lsb_first"] == target["bits_lsb_first"] == list(range(lo, hi + 1))
        assert result["position_pairs"] == [{"source_bit": b, "target_bit": b} for b in range(lo, hi + 1)]
        assert result["nonblocking"] is n["isNonBlocking"]
        assert result["functional_influence"] == result["guard_feasibility"] == "not_proven"
        mapped.append([path, row["instance"], row["context"], title, name, typ, result["nonblocking"], lo, hi])
        if design == "fixture":
            fixture[row["source"]["line"]] = (title, name, lo, hi, result["nonblocking"])
    assert not remaining and not report["historical_graph_promoted"]
    counts = report["counts"]
    actual = tuple(counts[k] for k in ("named_sites", "admitted", "refused", "position_pairs"))
    if design == "fixture":
        assert actual == (3, 2, 1, 16) and fixture == FIXTURE_VALUES
    else:
        fingerprint = hashlib.sha256(json.dumps(sorted(mapped), ensure_ascii=True, separators=(",", ":")).encode())
        assert (*actual, fingerprint.hexdigest()) == EXPECTED[design], (*actual, fingerprint.hexdigest())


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

    def case(name, folder):
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (load(folder / k) for k in INPUTS[1:])
        report, inventory = audit_non_selection_copies(ast, index, graph)
        path = run / f"{name}.non-selection-copies.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, inventory, ast, name)
        if reports_root is not None and name in ("alu", "core"):
            siblings = list((reports_root / "pr156").glob("run-*/summary.json"))
            assert len(siblings) == 1
            sibling = load(siblings[0])
            assert sibling["status"] == "passed"
            previous = sibling["cases"][name]
            assert previous["input_sha256"] == hashes
            prior_detail = siblings[0].parent / previous["detail_file"]
            assert file_sha(prior_detail) == previous["detail_sha256"] and load(prior_detail) == inventory
            summary.setdefault("matched_pr156_cases", []).append(name)
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture")
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = load(ref)
        assert diag["status"] == "passed"
        case("alu", ref.parent / "alu")
        case("core", Path(diag["core_reference_report"]).parent / "static")
        if reports_root is not None:
            assert summary["matched_pr156_cases"] == ["alu", "core"]
            summary["sibling_comparison"] = "pr156_exact"
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=256, output_checks=513)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR158", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
