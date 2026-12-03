"""Verify the structured pattern and, on shared inputs, the 13-site union."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_structured_pattern_candidates import audit_omitted_structured_patterns
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_structured_pattern_pr152"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
CSR = "cv32e40p_core.cs_registers_i"
PACKED_TO_INPUT = [17, 11, 12, 7, 4, 3, 0]
FIELDS = {"uie": [6], "mie": [5], "upie": [4], "mpie": [3], "mpp": [1, 2], "mprv": [0]}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(report, owner, line, refused_line, struct, target, source, enum_names):
    sites = {r["source"]["line"]: r for r in report["items"]}
    refused = set() if refused_line is None else {refused_line}
    assert set(sites) == {line} | refused
    assert report["counts"] == {"sites": 1 + len(refused), "candidates": 1, "refused": len(refused),
                                "mapped_positions": 7}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert all(r["historical_flat_assignment_id"] is None for r in sites.values())
    assert all(sites[i]["reason"] == "unsupported_localparam_reference" for i in refused)
    row = sites[line]
    c = row["candidate"]
    assert row["instance"] == owner and row["context"] == "AlwaysComb"
    assert c["target"] == f"{owner}.{target}" and c["struct_type"] == struct and c["packed_width"] == 7
    assert set(c["fields"]) == set(FIELDS)
    pairs = []
    for field, dst in FIELDS.items():
        f = c["fields"][field]
        assert f["packed_target_bits_lsb_first"] == dst
        assert f["field_bits_lsb_first"] == list(range(len(dst)))
        assert f["source"]["signal"] == f"{owner}.{source}"
        asserted = [PACKED_TO_INPUT[i] for i in dst]
        assert f["source"]["bits_lsb_first"] == asserted
        assert sorted(x["value"] for x in f["selector_proofs"]) == asserted
        pairs.extend(zip(dst, f["source"]["bits_lsb_first"]))
        if field == "mpp":
            assert f["enum_cast"]["encodings"] == [
                {"member": name, "value": i} for i, name in enumerate(enum_names)]
        else:
            assert f["enum_cast"] is None
    for code in range(128):
        source_data = sum((code >> dst & 1) << src for dst, src in enumerate(PACKED_TO_INPUT))
        assert sum((source_data >> src & 1) << dst for dst, src in pairs) == code


def verify_union(root, hashes, omissions, current):
    paths = {r["ast_path"] for r in current["items"] if "candidate" in r}
    counts = {"152": len(paths)}
    for pr in range(147, 152):
        eligible = []
        for path in (root / f"pr{pr}").glob("run-*/summary.json"):
            manifest = load(path)
            case = manifest.get("cases", {}).get("core", {})
            if manifest.get("status") == "passed" and case.get("input_sha256") == hashes:
                eligible.append((path.parent, case))
        assert len(eligible) == 1, (pr, len(eligible))
        parent, case = eligible[0]
        detail = parent / case["detail_file"]
        assert file_sha(detail) == case["detail_sha256"]
        candidates = [r for r in load(detail)["items"] if "candidate" in r]
        observed = {r["ast_path"] for r in candidates}
        assert len(observed) == len(candidates) and paths.isdisjoint(observed)
        assert all(r["historical_flat_assignment_id"] is None for r in candidates)
        counts[str(pr)] = len(observed)
        paths.update(observed)
    assert paths == {r["ast_path"] for r in omissions["items"]
                     if r["classification"] == "selection_gate_missed_syntax"}
    assert len(paths) == 13
    return counts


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
        index, graph = (load(folder / k) for k in INPUTS[1:])
        report, omissions = audit_omitted_structured_patterns(ast, index, graph)
        path = run / f"{name}.omitted-structured-pattern.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, *oracle)
        if name == "core" and reports_root is not None:
            summaries = list((reports_root / "pr146").glob("run-*/summary.json"))
            assert len(summaries) == 1
            sibling = load(summaries[0])
            detail = summaries[0].parent / sibling["detail_file"]
            assert sibling["status"] == "passed" and sibling["input_sha256"] == hashes
            assert file_sha(detail) == sibling["detail_sha256"] and load(detail) == omissions
            summary["sibling_comparison"] = "pr146_exact"
            summary["omission_union"] = verify_union(reports_root, hashes, omissions, report)
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture", TOP, 16, 18, "pattern_types::status_t", "value", "data_i", ("U", "S", "H", "M"))
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = load(ref)
        assert diag["status"] == "passed"
        case("core", Path(diag["core_reference_report"]).parent / "static", CSR, 954, None,
             "cv32e40p_pkg::Status_t", "mstatus_n", "csr_wdata_int",
             ("PRIV_LVL_U", "PRIV_LVL_S", "PRIV_LVL_H", "PRIV_LVL_M"))
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=512, output_checks=512, numeric_checks_per_case=128)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR152", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
