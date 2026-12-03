"""Reconcile pairwise syntactic relations in the independently enumerated writer contexts."""
import argparse
from collections import Counter
import json
from itertools import combinations
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_pair_relations import audit_writer_pairs
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
# Derived independently from the PR178 syntax-only contexts before coding.
EXPECTED = {
    "cv32e40p_core.id_stage_i.controller_i.ctrl_fsm_ns": (
        70, {"different_branches_of_same_construct": 2213, "ordered_statement_list_if_both_execute": 202},
        "fb25ea3050098439a8d967955420c6dc7bb7c2a4b2b2c4229d3020d91a850fed"),
    "cv32e40p_core.id_stage_i.decoder_i.csr_op_o": (
        1, {}, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"),
}


def verify(design, ast, source, report):
    prior = {group["target"]: group["observed_direct_sites"] for group in source["targets"]}
    observed = {}
    total = 0
    for group in report["targets"]:
        target = group["target"]
        rows = prior.pop(target)
        choices = {row["ast_path"]: row for row in rows}
        clear = set(combinations(sorted(choices), 2))
        signatures = []
        counts = Counter()
        for row in group["pairs"]:
            a, b = row["first_ast_path"], row["second_ast_path"]
            clear.remove((a, b))
            first, second = [choices[p]["ancestry"] for p in (a, b)]
            apt = {(c["ast_path"], c["branch"], c.get("item_index")) for c in first["controls"]}
            bpt = {(c["ast_path"], c["branch"], c.get("item_index")) for c in second["controls"]}
            conflicts = sorted({x[0] for x in apt - bpt if any(y[0] == x[0] for y in bpt - apt)})
            relation, evidence = row["relation"], row["evidence_ast_path"]
            assert first["process_ast_path"] == second["process_ast_path"]
            if conflicts:
                assert relation == "different_branches_of_same_construct" and evidence == conflicts[0]
            else:
                assert relation == "ordered_statement_list_if_both_execute"
                ordered = sorted((a, b), key=lambda path: tuple(int(p) if p.isdecimal() else p
                                                               for p in path.split("/")))
                assert evidence == ordered[0]
                aa, bb = a.split("/"), b.split("/")
                i = next(i for i, pair in enumerate(zip(aa, bb)) if pair[0] != pair[1])
                assert aa[i - 1] == "list"
                parent = dereference(ast, "/".join(aa[:i - 1]))
                assert parent["kind"] in ("List", "StatementList")
            counts[relation] += 1
            signatures.append([a, b, relation, evidence])
        assert not clear and dict(counts) == group["counts"] and group["writer_count"] == len(rows)
        observed[target] = (len(rows), dict(counts), fingerprint(signatures))
        total += len(signatures)
    assert not prior and observed == (EXPECTED if design == "core" else {})
    assert total == report["pair_count"] and not report["historical_graph_promoted"]
    assert report["priority"] == report["timing"] == report["guard_feasibility"] == "not_proven"
    return total


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}
    try:
        reference = reference.resolve()
        diagnostics = load(reference)
        assert diagnostics["status"] == "passed"
        folders = {"alu": reference.parent / "alu",
                   "core": Path(diagnostics["core_reference_report"]).resolve().parent / "static"}
        for design, folder in folders.items():
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, source_digest = sibling_case(reports_root, 178, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            report = audit_writer_pairs(ast, context)
            path = run / f"{design}.writer-pair-relations.json"
            path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            total = verify(design, ast, context, report)
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": path.name, "detail_sha256": file_sha(path),
                "pr178_detail_sha256": source_digest, "pair_count": total,
            }
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR181", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
