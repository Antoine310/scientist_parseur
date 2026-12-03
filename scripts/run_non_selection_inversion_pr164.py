"""Replay the exact PR163 residual and verify direct inversions independently."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_inversion_candidates import audit_inversions
from rtlprep.non_selection_residuals import reconcile
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_inversion_pr164"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Oracle frozen from the certified post-#163 AST, independent of the producer.
ALU = {
    ("cv32e40p_alu.sv", 59): ("operand_a_neg", "operand_a_i", "BitwiseNot", 32),
    ("cv32e40p_alu.sv", 79): ("operand_b_neg", "operand_b_i", "BitwiseNot", 32),
    ("cv32e40p_alu.sv", 418): ("cmp_result", "is_equal", "BitwiseNot", 4),
    ("cv32e40p_alu.sv", 422): ("cmp_result", "is_greater", "BitwiseNot", 4),
    ("cv32e40p_alu.sv", 814): ("bmask_inv", "bmask", "BitwiseNot", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_prefetch_controller.sv", 210): ("fifo_valid", "fifo_empty_i", "LogicalNot", 1),
    ("cv32e40p_aligner.sv", 154): ("aligner_ready_o", "fetch_valid_i", "LogicalNot", 1),
    ("cv32e40p_decoder.sv", 2720): ("mret_insn_o", "illegal_insn_o", "BitwiseNot", 1),
    ("cv32e40p_decoder.sv", 2727): ("uret_insn_o", "illegal_insn_o", "BitwiseNot", 1),
    ("cv32e40p_decoder.sv", 2733): ("illegal_insn_o", "debug_mode_i", "LogicalNot", 1),
    **{("cv32e40p_controller.sv", line): ("csr_save_cause_o", "debug_mode_q", "LogicalNot", 1)
       for line in (473, 929, 940)},
    ("cv32e40p_controller.sv", 1077): ("csr_restore_mret_id_o", "debug_mode_q", "LogicalNot", 1),
    ("cv32e40p_controller.sv", 1081): ("csr_restore_uret_id_o", "debug_mode_q", "LogicalNot", 1),
}
REFUSED = {("cv32e40p_alu.sv", 421): "not_direct_named_operand",
           ("cv32e40p_alu_div.sv", 117): "not_direct_named_operand"}
EXPECTED = {
    "alu": (ALU, REFUSED, 43),
    "core": (CORE, {**REFUSED, ("cv32e40p_int_controller.sv", 76): "unsupported_unary_operator"}, 342),
    "fixture": ({(FIXTURE.name, 8): ("logical_o", "select_i", "LogicalNot", 1),
                 (FIXTURE.name, 9): ("scalar_o", "select_i", "BitwiseNot", 1),
                 (FIXTURE.name, 11): ("vector_o", "word_i", "BitwiseNot", 4)},
                {(FIXTURE.name, 12): "not_direct_named_operand"}, 1),
}


def verify(name, report, rows, ast):
    scope = {r["ast_path"]: r for r in rows if r["non_conversion_kind"] == "UnaryOp"}
    seen, admitted = set(), set()
    observed, refused = {}, {}
    positions = 0
    for row in report["items"]:
        path = row["ast_path"]
        assert path in scope and path not in seen
        assert {k: v for k, v in row.items() if k not in ("reason", "candidate")} == scope[path]
        seen.add(path)
        assert ("candidate" in row) != ("reason" in row)
        site = (Path(row["source"]["file"]).name, row["source"]["line"])
        assert site not in observed and site not in refused
        if "reason" in row:
            refused[site] = row["reason"]
            continue
        admitted.add(path)
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        source = rhs["operand"]
        cand = row["candidate"]
        target_name, source_name = (e["symbol"].split(" ", 1)[1] for e in (lhs, source))
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        assert cand["operator"] == rhs["op"]
        assert cand["source"]["signal"] == row["instance"] + "." + source_name
        assert cand["target"]["signal"] == row["instance"] + "." + target_name
        assert cand["source"]["type"] == cand["target"]["type"] == lhs["type"] == source["type"]
        assert cand["source"]["bits_lsb_first"] == cand["target"]["bits_lsb_first"] == list(range(width))
        assert cand["inverted_pairs"] == [{"target_bit": i, "source_bit": i} for i in range(width)]
        assert cand["binary_truth_table"] == {"0": "1", "1": "0"}
        # Every coordinate is exercised with single-hot and single-cold words.
        mask = (1 << width) - 1
        values = {0, mask} | {1 << i for i in range(width)} | {mask ^ (1 << i) for i in range(width)}
        for value in values:
            reconstructed = sum(int(cand["binary_truth_table"][str((value >> p["source_bit"]) & 1)])
                                << p["target_bit"] for p in cand["inverted_pairs"])
            assert reconstructed == mask - value
        observed[site] = (target_name, source_name, rhs["op"], width)
        positions += width
    expected, expected_refused, remaining_count = EXPECTED[name]
    assert seen == set(scope)
    assert observed == expected and refused == expected_refused, (name, observed, refused)
    assert report["counts"] == {"sites": len(scope), "admitted": len(admitted), "refused": len(refused),
                               "inverted_positions": positions,
                               "refusals_by_reason": dict(Counter(refused.values()))}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    remaining = [[r["ast_path"], r["instance"]] for r in rows if r["ast_path"] not in admitted]
    if name != "fixture":
        assert len(remaining) == remaining_count, (name, len(remaining))
    return {"sites": len(remaining), "path_instance_sha256": fingerprint(remaining)}


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}

    def case(name, folder):
        hashes = {key: file_sha(folder / key) for key in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (load(folder / key) for key in INPUTS[1:])
        inventory, _ = audit_non_selection_inventory(ast, index, graph)
        lineage = {}
        if name == "fixture":
            rows = inventory["items"]
        else:
            previous, lineage["156"] = sibling_case(reports_root, 156, name, hashes)
            assert inventory == previous
            reports = {}
            for number in range(157, 164):
                detail, lineage[str(number)] = sibling_case(reports_root, number, name, hashes)
                reports[str(number)] = detail["fills"] if number == 160 else detail
            rows = reconcile(inventory, reports)["items"]
            previous_summary, = (reports_root / "pr163").glob("run-*/summary.json")
            prior = load(previous_summary)["cases"][name]["remaining"]
            assert prior == {"sites": len(rows),
                             "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}
        report = audit_inversions(ast, index, rows)
        remaining = verify(name, report, rows, ast)
        detail = run / f"{name}.non-selection-inversion.json"
        detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "sibling_detail_sha256": lineage,
            "detail_file": detail.name, "detail_sha256": file_sha(detail),
            "counts": report["counts"], "remaining": remaining,
        }
        assert hashes == {key: file_sha(folder / key) for key in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture")
        reference = reference.resolve()
        diagnostics = load(reference)
        assert diagnostics["status"] == "passed"
        case("alu", reference.parent / "alu")
        case("core", Path(diagnostics["core_reference_report"]).resolve().parent / "static")
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary.update(simulation=counts, simulation_xml=str(xml.relative_to(run)))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=512, output_checks=2048)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR164", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        prove(args.out, fixture=FIXTURE, top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference, args.reports_root)
