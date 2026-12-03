"""Reconcile the archived non-selection contracts and verify local binary fills."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_fill_candidates import KIND, audit_fills
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_residuals import reconcile
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_fill_pr160"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Extracted independently from CI 46996530901 and the pinned RTL source spans.
EXPECTED = {
    "alu": (65, "5e6d327a3eda756891577014d9921773d609814291b38a0bcbc8d7156d3295ab",
            14, 13, 282, "d5fa0ceb5007675f86ddd54de64c174d977b619a18f9db399e4e888441d13edf"),
    "core": (829, "786563ee3db033f906814a01fba1b7a6d6a1232953602deebc85bb786220cebd",
             113, 103, 1535, "bd340c716e4249dd0e7a31bc924ae3fededfde6666a5e9d460e0e396e81d64c3"),
}


def fingerprint(rows):
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def sibling_case(reports_root, number, name, inputs):
    summary, = (reports_root / f"pr{number}").glob("run-*/summary.json")
    report = load(summary)
    assert report["status"] == "passed"
    case = report["cases"][name]
    assert case["input_sha256"] == inputs
    path = summary.parent / case["detail_file"]
    assert file_sha(path) == case["detail_sha256"]
    return load(path), case["detail_sha256"]


def source_token(leaf, pinned_sources):
    file = leaf["source_file_start"]
    line = leaf["source_line_start"]
    assert leaf["source_file_end"] == file and leaf["source_line_end"] == line
    if pinned_sources is None:
        assert Path(file).resolve() == FIXTURE
        path = FIXTURE
    else:
        suffix = file.split("/official_sources/", 1)[1]
        path = (pinned_sources / suffix).resolve()
        assert path.is_relative_to(pinned_sources)
    source = path.read_text(encoding="utf-8").splitlines()[line - 1]
    return source[leaf["source_column_start"] - 1:leaf["source_column_end"] - 1]


def verify(name, fills, before, ast, pinned_sources):
    scope = {row["ast_path"] for row in before["items"] if row["non_conversion_kind"] == KIND}
    paths = [row["ast_path"] for row in fills["items"]]
    assert len(set(paths)) == len(paths) and set(paths) == scope
    admitted = []
    observed_fixture = {}
    refusals = {}
    for row in fills["items"]:
        path = row["ast_path"]
        node = dereference(ast, path)
        leaf = dereference(ast, row["non_conversion_ast_path"])
        token = source_token(leaf, pinned_sources)
        if "candidate" not in row:
            refusals[leaf["source_line_start"]] = row["reason"]
            continue
        result = row["candidate"]
        target = result["target"]
        assert node["right"] is leaf and token in ("'0", "'1")
        name_only = node["left"]["symbol"].split(" ", 1)[1]
        assert target["signal"] == row["instance"] + "." + name_only
        typ = leaf["type"]
        assert target["type"] == node["left"]["type"] == node["type"] == typ
        bounds = typ.removeprefix("logic").strip("[]").split(":")
        hi, lo = map(int, bounds) if bounds != [""] else (0, 0)
        assert target["bits_lsb_first"] == list(range(lo, hi + 1))
        assert result["values_lsb_first"] == [token[1]] * (hi - lo + 1)
        assert result["fill"] == token[1] and result["nonblocking"] is node["isNonBlocking"]
        admitted.append([path, row["instance"], row["context"], name_only, typ,
                         node["isNonBlocking"], lo, hi, token[1]])
        observed_fixture[leaf["source_line_start"]] = (name_only, token)
    values = sum(row[7] - row[6] + 1 for row in admitted)
    counts = fills["counts"]
    assert (counts["sites"], counts["admitted"], counts["refused"], counts["value_coordinates"]) == (
        len(scope), len(admitted), len(scope) - len(admitted), values)
    if name == "fixture":
        assert observed_fixture == {9: ("clear", "'0"), 10: ("wide", "'1"),
                                   13: ("sampled", "'1"), 14: ("sampled", "'0")}
        assert refusals == {11: "not_uniform_binary_fill"}
    else:
        # Source filenames in the census receipts include a run directory.
        residual_rows = [[row["ast_path"], row["instance"]] for row in before["items"]]
        actual = (len(residual_rows), fingerprint(residual_rows),
                  len(scope), len(admitted), values, fingerprint(admitted))
        assert actual == EXPECTED[name], actual


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}

    def case(name, folder, pinned_sources=None):
        hashes = {key: file_sha(folder / key) for key in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (load(folder / key) for key in INPUTS[1:])
        inventory, _ = audit_non_selection_inventory(ast, index, graph)
        reports = {}
        lineage = {}
        if name != "fixture":
            previous, lineage["156"] = sibling_case(reports_root, 156, name, hashes)
            assert inventory == previous
            for number in (157, 158, 159):
                key = str(number)
                reports[key], lineage[key] = sibling_case(reports_root, number, name, hashes)
        before = reconcile(inventory, reports)
        fills = audit_fills(ast, index, before)
        remaining = reconcile(inventory, {**reports, "160": fills})
        detail = run / f"{name}.non-selection-fill.json"
        detail.write_text(json.dumps({"before": before, "fills": fills, "remaining": remaining}, indent=2),
                          encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "sibling_detail_sha256": lineage,
            "detail_file": detail.name, "detail_sha256": file_sha(detail),
            "fills": fills["counts"], "remaining": remaining["counts"],
        }
        verify(name, fills, before, ast, pinned_sources)
        assert hashes == {key: file_sha(folder / key) for key in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture")
        reference = reference.resolve()
        diagnostics = load(reference)
        assert diagnostics["status"] == "passed"
        core = Path(diagnostics["core_reference_report"]).resolve().parent
        sources = (core / "official_sources").resolve()
        case("alu", reference.parent / "alu", sources)
        case("core", core / "static", sources)
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary.update(simulation=counts, simulation_xml=str(xml.relative_to(run)))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", output_checks=4)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR160", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
