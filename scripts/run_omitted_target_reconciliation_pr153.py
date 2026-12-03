"""Reconcile five refusals with prior native PR107/108 positional evidence."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_omissions import audit_omissions
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.csr_target_audit import audit_targets
from rtlprep.generate_nba_targets import audit_generate_targets
from rtlprep.omitted_target_reconciliation import reconcile_refused_targets
from scripts.rtl_fixtures import load_lock
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics

ROOT = Path(__file__).resolve().parents[1]
CSR = "cv32e40p_core.cs_registers_i"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def previous(root, pr, hashes):
    matches = list((root / f"pr{pr}").glob("run-*/summary.json"))
    assert len(matches) == 1
    report = load(matches[0])
    assert report["status"] == "passed"
    if pr == 146:
        case = report
    else:
        core = [case for case in report["cases"] if case["name"] == "core"]
        assert len(core) == 1
        case = core[0]
    assert case["input_sha256"] == hashes
    path = matches[0].parent / case["detail_file"]
    assert file_sha(path) == case["detail_sha256"]
    return load(path)


def verify(report):
    rows = {r["receipt"]["source"]["line"]: r for r in report["items"]}
    assert set(rows) == {999, 1002, 1006, 1272, 1273}
    assert report["counts"] == {"sites": 5, "member_sites": 3, "member_positions": 3,
                                "generated_sites": 2, "generated_positions": 33}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == report["new_records"] == 0
    for line, field, bit in ((999, "ebreakm", 15), (1002, "stepie", 11), (1006, "step", 2)):
        row = rows[line]
        assert row["receipt"]["context"] == "AlwaysComb" and row["exact_target"] == CSR + ".dcsr_n"
        evidence = row["native_evidence"]
        assert evidence["producer_pr"] == 107 and len(evidence["positions"]) == 1
        record = evidence["positions"][0]
        assert record["source"]["signal"] == CSR + ".csr_wdata_int" and record["source"]["position"] == bit
        assert record["source"]["coordinate_kind"] == "declared_index"
        assert record["target"]["field"] == field and record["target"]["position"] == bit
        assert record["target"]["coordinate_kind"] == "packed_struct_offset"
    for line, target, pairs in ((1272, "tmatch_control_exec_q", [(2, 0)]),
                                (1273, "tmatch_value_q", [(i, i) for i in range(32)])):
        row = rows[line]
        name = f"{CSR}.gen_trigger_regs.{target}"
        assert row["receipt"]["context"] == "AlwaysFF" and row["exact_target"] == name
        evidence = row["native_evidence"]
        assert evidence["producer_pr"] == 108
        assert evidence["positions"] == [
            {"relation": "generate_nba_sampled_position_candidate",
             "source": {"signal": CSR + ".csr_wdata_int", "bit": src},
             "target": {"signal": name, "bit": dst}}
            for src, dst in pairs]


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
    summary = {"status": "failed", "mode": "native_replay" if reports_root is None else "exact_siblings"}
    try:
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = load(ref)
        assert diag["status"] == "passed"
        folder = Path(diag["core_reference_report"]).parent / "static"
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        if reports_root is None:
            ast = read_ast(folder / INPUTS[0])
            index, graph = (load(folder / k) for k in INPUTS[1:])
            omissions, _ = audit_omissions(ast, index, graph)
            targets = audit_targets(ast, index, graph)
            generated = audit_generate_targets(ast, index, graph)
        else:
            omissions, targets, generated = (previous(reports_root, pr, hashes) for pr in (146, 107, 108))
        report = reconcile_refused_targets(omissions, targets, generated)
        path = run / "core.refused-target-reconciliation.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        verify(report)
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}
        summary.update(status="passed", input_sha256=hashes, counts=report["counts"],
                       detail_file=path.name, detail_sha256=file_sha(path))
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR153", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
