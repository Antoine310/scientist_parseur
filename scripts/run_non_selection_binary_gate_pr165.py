"""Replay the exact PR164 residual and verify direct binary gates independently."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_binary_gate_candidates import audit_binary_gates
from rtlprep.non_selection_residuals import reconcile
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_binary_gate_pr165"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Oracle frozen independently from the PR164 CI AST and residual.
ALU = {
    ("cv32e40p_alu.sv", 420): ("cmp_result", "is_greater", "is_equal", "BinaryOr", 4),
    ("cv32e40p_alu.sv", 823): ("bclr_result", "operand_a_i", "bmask_inv", "BinaryAnd", 32),
    ("cv32e40p_alu.sv", 824): ("bset_result", "operand_a_i", "bmask", "BinaryOr", 32),
    ("cv32e40p_alu.sv", 933): ("result_o", "operand_a_i", "operand_b_i", "BinaryAnd", 32),
    ("cv32e40p_alu.sv", 934): ("result_o", "operand_a_i", "operand_b_i", "BinaryOr", 32),
    ("cv32e40p_alu.sv", 935): ("result_o", "operand_a_i", "operand_b_i", "BinaryXor", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_sim_clock_gate.sv", 28): ("clk_o", "clk_i", "clk_en", "BinaryAnd", 1),
    ("cv32e40p_prefetch_controller.sv", 212): ("fifo_pop_o", "fifo_valid", "fetch_ready_i", "LogicalAnd", 1),
    ("cv32e40p_prefetch_controller.sv", 223): ("count_up", "trans_valid_o", "trans_ready_i", "LogicalAnd", 1),
    ("cv32e40p_if_stage.sv", 254): ("if_ready", "fetch_valid", "id_ready_i", "BinaryAnd", 1),
    **{("cv32e40p_aligner.sv", line): ("update_state", "fetch_valid_i", "if_valid_i", "BinaryAnd", 1)
       for line in (113, 125, 141, 201, 212)},
    ("cv32e40p_id_stage.sv", 558): ("branch_taken_ex", "branch_in_ex_o", "branch_decision_i", "LogicalAnd", 1),
    ("cv32e40p_id_stage.sv", 561): ("mult_en", "mult_int_en", "mult_dot_en", "BinaryOr", 1),
    ("cv32e40p_controller.sv", 1470): ("debug_req_pending", "debug_req_i", "debug_req_q", "LogicalOr", 1),
    ("cv32e40p_int_controller.sv", 73): ("irq_local_qual", "irq_q", "mie_bypass_i", "BinaryAnd", 32),
    ("cv32e40p_load_store_unit.sv", 203): ("p_elw_start_o", "data_load_event_ex_i", "data_req_o", "LogicalAnd", 1),
    ("cv32e40p_load_store_unit.sv", 403): ("ctrl_update", "lsu_ready_ex_o", "data_req_ex_i", "LogicalAnd", 1),
    ("cv32e40p_load_store_unit.sv", 415): ("count_up", "trans_valid", "trans_ready", "LogicalAnd", 1),
    ("cv32e40p_cs_registers.sv", 264): ("csr_mie_wdata", "csr_wdata_i", "mie_q", "BinaryOr", 32),
    ("cv32e40p_cs_registers.sv", 1029): ("fflags_n", "fflags_i", "fflags_q", "BinaryOr", 5),
    ("cv32e40p_cs_registers.sv", 1091): ("csr_wdata_int", "csr_wdata_i", "csr_rdata_o", "BinaryOr", 32),
}
CORE_REFUSALS = {
    ("cv32e40p_sim_clock_gate.sv", 25): "unsupported_gate_context",
    ("cv32e40p_int_controller.sv", 64): "unsupported_gate_context",
    ("cv32e40p_id_stage.sv", 1664): "unsupported_gate_context",
    ("cv32e40p_id_stage.sv", 1666): "unsupported_gate_context",
    ("cv32e40p_cs_registers.sv", 970): "unproven_exact_signal_identity_or_type",
}
EXPECTED = {
    "core": (CORE, CORE_REFUSALS, 317),
    "alu": (ALU, {}, 37),
    "fixture": ({(FIXTURE.name, 8): ("and_o", "select_i", "flag_i", "LogicalAnd", 1),
                 (FIXTURE.name, 9): ("or_o", "select_i", "flag_i", "LogicalOr", 1),
                 (FIXTURE.name, 10): ("band_o", "a_i", "b_i", "BinaryAnd", 4),
                 (FIXTURE.name, 11): ("bor_o", "a_i", "b_i", "BinaryOr", 4),
                 (FIXTURE.name, 12): ("bxor_o", "a_i", "b_i", "BinaryXor", 4)},
                {(FIXTURE.name, 14): "unsupported_gate_context"}, None),
}
OPERATORS = {"BinaryAnd": lambda a, b: a & b, "LogicalAnd": lambda a, b: a & b,
             "BinaryOr": lambda a, b: a | b, "LogicalOr": lambda a, b: a | b,
             "BinaryXor": lambda a, b: a ^ b}


def verify(name, report, rows, ast):
    scope = {}
    for row in rows:
        expr = dereference(ast, row["non_conversion_ast_path"])
        if (expr.get("kind") == "BinaryOp" and expr.get("op") in OPERATORS
                and expr.get("left", {}).get("kind") == expr.get("right", {}).get("kind") == "NamedValue"):
            scope[row["ast_path"]] = row
    seen, admitted = set(), set()
    observed, refused = {}, {}
    positions, comparisons = 0, 0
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
        cand = row["candidate"]
        target, left, right = (expr["symbol"].split(" ", 1)[1] for expr in (lhs, rhs["left"], rhs["right"]))
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        for key, signal, expr in (("target", target, lhs), ("left", left, rhs["left"]), ("right", right, rhs["right"])):
            assert cand[key]["signal"] == row["instance"] + "." + signal
            assert cand[key]["type"] == lhs["type"] == expr["type"]
            assert cand[key]["bits_lsb_first"] == list(range(width))
        assert cand["operator"] == rhs["op"]
        assert cand["coordinates"] == [{"target_bit": i, "left_bit": i, "right_bit": i} for i in range(width)]
        op = OPERATORS[rhs["op"]]
        assert cand["binary_truth_table"] == {f"{a}{b}": str(op(a, b)) for a in range(2) for b in range(2)}
        mask = (1 << width) - 1
        # All local bit valuations, plus cross-coordinate probes on wider words.
        words = sorted({0, mask} | {1 << i for i in range(width)} | {mask ^ (1 << i) for i in range(width)})
        for a in words:
            for b in words:
                rebuilt = sum(int(cand["binary_truth_table"][f"{(a >> p['left_bit']) & 1}{(b >> p['right_bit']) & 1}"])
                              << p["target_bit"] for p in cand["coordinates"])
                assert rebuilt == op(a, b)
                comparisons += 1
        observed[site] = (target, left, right, rhs["op"], width)
        positions += width
    expected, expected_refused, remaining_count = EXPECTED[name]
    assert seen == set(scope)
    assert observed == expected and refused == expected_refused, (name, observed, refused)
    assert report["counts"] == {"sites": len(scope), "admitted": len(admitted), "refused": len(refused),
                               "output_coordinates": positions, "refusals_by_reason": dict(Counter(refused.values()))}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    remaining = [[r["ast_path"], r["instance"]] for r in rows if r["ast_path"] not in admitted]
    if remaining_count is not None:
        assert len(remaining) == remaining_count, (name, len(remaining))
    else:
        assert any(r["source"]["line"] == 13 and r["ast_path"] not in admitted for r in rows)
    return {"sites": len(remaining), "path_instance_sha256": fingerprint(remaining)}, comparisons


def execute(out, reference, reports_root, pr164_reports_root=None):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}
    pr164_reports_root = pr164_reports_root or reports_root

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
            for number in range(157, 165):
                root = pr164_reports_root if number == 164 else reports_root
                detail, lineage[str(number)] = sibling_case(root, number, name, hashes)
                reports[str(number)] = detail["fills"] if number == 160 else detail
            rows = reconcile(inventory, reports)["items"]
            previous_summary, = (pr164_reports_root / "pr164").glob("run-*/summary.json")
            prior = load(previous_summary)["cases"][name]["remaining"]
            assert prior == {"sites": len(rows),
                             "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}
        report = audit_binary_gates(ast, index, rows)
        remaining, comparisons = verify(name, report, rows, ast)
        detail = run / f"{name}.non-selection-binary-gate.json"
        detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "sibling_detail_sha256": lineage,
            "detail_file": detail.name, "detail_sha256": file_sha(detail),
            "counts": report["counts"], "remaining": remaining, "numeric_comparisons": comparisons,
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
        summary.update(status="passed", vectors=1024, output_checks=6144)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR165", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--pr164-reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        prove(args.out, fixture=FIXTURE, top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference, args.reports_root, args.pr164_reports_root)
