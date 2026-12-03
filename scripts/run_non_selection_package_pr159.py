"""Verify exact package-value candidates on fixture and certified corpus inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_package_candidates import COPY_REFUSAL, audit_non_selection_package_values
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_package_pr159"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Derived independently from package declarations and references in the PR156 archive.
EXPECTED = {
    "alu": (0, 0, 0, 0, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"),
    "core": (252, 250, 2, 745, "a84eca4ce182e42f3c313af459fefd9122e1476f8aab9726d4ea8e248af52a7a"),
}
FIXTURE_VALUES = {13: ("WIDE", "wide", 0xFEDCBA98), 17: ("FOUR", "word", 10)}


def verify(report, copies, ast, design):
    remaining = {r["ast_path"]: r for r in copies["items"] if r.get("reason") == COPY_REFUSAL}
    root = ast["design"]["members"]
    packages = [n for n in root if n["kind"] == "Package"]
    packages.extend(x for n in root if n["kind"] == "CompilationUnit"
                    for x in n.get("members", []) if x["kind"] == "Package")
    declarations = {f"{m['addr']} {m['name']}": (p["name"], m) for p in packages
                    for m in p["members"] if m["kind"] == "Parameter"}
    mapped = []
    fixture = {}
    for row in report["items"]:
        path = row["ast_path"]
        prior = remaining.pop(path)
        assert {k: v for k, v in row.items() if k not in ("candidate", "reason")} == {
            k: v for k, v in prior.items() if k != "reason"}
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            assert row["reason"] == "reference_is_instance_parameter"
            if design == "fixture":
                assert row["source"]["line"] == 14
            continue
        n = dereference(ast, path)
        package, decl = declarations[n["right"]["symbol"]]
        assert decl["isLocal"] and decl["isBody"] and not decl["isPort"]
        result = row["candidate"]
        target = result["target"]
        title = n["left"]["symbol"].split(" ", 1)[1]
        size, value = decl["initializer"]["operand"]["value"].split("'")
        width = int(size)
        expected = int(value[1:], {"b": 2, "o": 8, "d": 10, "h": 16}[value[0].lower()])
        observed = int("".join(reversed(result["values_lsb_first"])), 2)
        assert len(result["values_lsb_first"]) == width and observed == expected
        assert target["bits_lsb_first"] == list(range(width)) and target["signal"].rsplit(".", 1)[1] == title
        assert result["package"] == package and result["parameter"] == decl["name"]
        assert result["nonblocking"] is n["isNonBlocking"]
        assert result["permanent_constant"] == "not_inferred" and result["guard_feasibility"] == "not_proven"
        mapped.append([path, row["instance"], row["context"], package, decl["name"], title,
                       target["type"], result["nonblocking"], observed])
        if design == "fixture":
            fixture[row["source"]["line"]] = (decl["name"], title, observed)
    assert not remaining and not report["historical_graph_promoted"]
    counts = report["counts"]
    actual = tuple(counts[k] for k in ("reference_sites", "admitted", "refused", "value_coordinates"))
    if design == "fixture":
        assert actual == (3, 2, 1, 36) and fixture == FIXTURE_VALUES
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
        report, copies = audit_non_selection_package_values(ast, index, graph)
        path = run / f"{name}.non-selection-package.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, copies, ast, name)
        if reports_root is not None and name in ("alu", "core"):
            siblings = list((reports_root / "pr158").glob("run-*/summary.json"))
            assert len(siblings) == 1
            sibling = load(siblings[0])
            assert sibling["status"] == "passed"
            previous = sibling["cases"][name]
            assert previous["input_sha256"] == hashes
            prior_detail = siblings[0].parent / previous["detail_file"]
            assert file_sha(prior_detail) == previous["detail_sha256"] and load(prior_detail) == copies
            summary.setdefault("matched_pr158_cases", []).append(name)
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
            assert summary["matched_pr158_cases"] == ["alu", "core"]
            summary["sibling_comparison"] = "pr158_exact"
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=2, output_checks=6)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR159", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
