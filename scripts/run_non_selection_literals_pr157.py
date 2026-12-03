"""Verify equal-width literal candidates against frozen corpus and fixture oracles."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_literal_candidates import audit_non_selection_literals
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_literals_pr157"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Independent traversal of the certified PR156 member archive.
EXPECTED = {
    "alu": (31, 31, 0, 64, "d775a9438a7b3b93ce0b829ea8f0b1a5536d9c3553ac70b94ea8c87ecbef8b3e"),
    "core": (1155, 1131, 24, 1827, "b98e959294c5efa7c08323b4c4e5123e35704a60313936fc5583e8892e24233e"),
}
FIXTURE_VALUES = {10: ("scalar", 1, 1), 11: ("wide", 64, (1 << 63) + 1),
                  14: ("word", 8, 133), 15: ("word", 8, 34), 18: ("sampled", 2, 2)}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dereference(ast, path):
    for token in path.split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        ast = ast[int(token)] if isinstance(ast, list) else ast[token]
    return ast


def verify(report, inventory, ast, design):
    scope = {r["ast_path"]: r for r in inventory["items"] if r["non_conversion_kind"] == "IntegerLiteral"}
    written = []
    seen = set()
    fixture = {}
    for row in report["items"]:
        path = row["ast_path"]
        assert path not in seen and path in scope
        seen.add(path)
        assert {k: v for k, v in row.items() if k not in ("candidate", "reason")} == scope[path]
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            if design == "fixture":
                assert row["source"]["line"] == 12 and row["reason"] == "literal_conversion_width_disagreement"
            continue
        result = row["candidate"]
        node = dereference(ast, path)
        leaf = node["right"]["operand"]
        size, value = leaf["value"].split("'")
        n = int(size)
        expected = int(value[1:], {"b": 2, "o": 8, "d": 10, "h": 16}[value[0].lower()])
        target = result["target"]
        title = node["left"]["symbol"].split(" ", 1)[1]
        assert target["signal"].rsplit(".", 1)[1] == title
        assert target["bits_lsb_first"] == list(range(n))
        observed = int("".join(reversed(result["values_lsb_first"])), 2)
        assert len(result["values_lsb_first"]) == n and observed == expected
        assert result["source_type"] == leaf["type"]
        assert result["result_type"] == node["right"]["type"] == target["type"]
        assert result["nonblocking"] is node["isNonBlocking"]
        assert result["permanent_constant"] == "not_inferred" and result["guard_feasibility"] == "not_proven"
        written.append([path, row["instance"], row["context"], title, result["result_type"],
                        result["nonblocking"], observed])
        if design == "fixture":
            fixture[row["source"]["line"]] = (title, n, observed)
    assert seen == set(scope)
    counts = report["counts"]
    actual = tuple(counts[k] for k in ("integer_sites", "admitted", "refused", "value_coordinates"))
    assert not report["historical_graph_promoted"]
    if design == "fixture":
        assert actual == (6, 5, 1, 83) and fixture == FIXTURE_VALUES
    else:
        fingerprint = hashlib.sha256(json.dumps(sorted(written), ensure_ascii=True, separators=(",", ":")).encode())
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
        report, inventory = audit_non_selection_literals(ast, index, graph)
        path = run / f"{name}.non-selection-literals.json"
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
        summary.update(status="passed", vectors=4, output_checks=6)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR157", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
