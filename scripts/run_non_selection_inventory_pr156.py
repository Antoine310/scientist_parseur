"""Verify the bounded PR102 non-selection census subdivision."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import CLASSIFICATION, audit_non_selection_inventory
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_capture_audit_pr102 import FIXTURE, TOP
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics

ROOT = Path(__file__).resolve().parents[1]

# Frozen from PR152's archived PR102 census and AST in run 46926417481.
EXPECTED = {
    "fixture": (1, {"0": 1}, {"NamedValue": 1}),
    "alu": (133, {"0": 99, "1": 34}, {
        "UnaryOp": 7, "BinaryOp": 22, "ConditionalOp": 15, "Call": 1,
        "NamedValue": 43, "UnbasedUnsizedIntegerLiteral": 14, "IntegerLiteral": 31,
    }),
    "core": (2594, {"0": 1308, "1": 1271, "2": 15}, {
        "ConditionalOp": 102, "IntegerLiteral": 1155, "NamedValue": 1061,
        "BinaryOp": 133, "UnaryOp": 18, "UnbasedUnsizedIntegerLiteral": 113,
        "Call": 1, "MemberAccess": 8, "StructuredAssignmentPattern": 3,
    }),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(report, census, name):
    counts = report["counts"]
    assert (counts["sites"], counts["conversion_depth"], counts["non_conversion_kind"]) == EXPECTED[name]
    assert not report["historical_graph_promoted"]
    expected = {r["ast_path"] for r in census["items"] if r["classification"] == CLASSIFICATION}
    paths = [r["ast_path"] for r in report["items"]]
    assert len(set(paths)) == len(paths) and set(paths) == expected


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
        report, census = audit_non_selection_inventory(ast, index, graph)
        path = run / f"{name}.non-selection-inventory.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, census, name)
        if reports_root is not None and name in ("alu", "core"):
            siblings = list((reports_root / "pr102").glob("run-*/summary.json"))
            assert len(siblings) == 1
            sibling = load(siblings[0])
            assert sibling["status"] == "passed"
            previous = next(c for c in sibling["cases"] if c["name"] == name)
            assert previous["input_sha256"] == hashes
            assert load(siblings[0].parent / previous["detail_file"]) == census
            summary.setdefault("matched_pr102_cases", []).append(name)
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
            assert summary["matched_pr102_cases"] == ["alu", "core"]
            summary["sibling_comparison"] = "pr102_exact"
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR156", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
