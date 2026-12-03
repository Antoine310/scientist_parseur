"""Replay the exact PR165 residual; check muxes against a frozen AST oracle."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_mux_candidates import audit_muxes
from rtlprep.non_selection_residuals import reconcile
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_mux_pr166"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Independently frozen from final PR165 artifact 15737647268.
ALU = {
    ("cv32e40p_alu.sv", 314): ("shift_result", "shift_left", "shift_left_result", "shift_right_result", 32),
    ("cv32e40p_alu_div.sv", 87): ("AddMux_D", "LoadEn_S", "OpA_DI", "BReg_DP", 32),
    ("cv32e40p_alu_div.sv", 99): ("OutMux_D", "RemSel_SP", "AReg_DP", "ResReg_DP_rev", 32),
    ("cv32e40p_alu_div.sv", 182): ("CompInv_SN", "LoadEn_S", "OpBSign_SI", "CompInv_SP", 1),
    ("cv32e40p_alu_div.sv", 187): ("AReg_DN", "ARegEn_S", "AddOut_D", "AReg_DP", 32),
    ("cv32e40p_alu_div.sv", 188): ("BReg_DN", "BRegEn_S", "BMux_D", "BReg_DP", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_prefetch_controller.sv", 192): ("trans_addr_o", "branch_i", "aligned_branch_addr", "trans_addr_q", 32),
    ("cv32e40p_prefetch_buffer.sv", 144): ("fetch_rdata_o", "fifo_empty", "resp_rdata", "fifo_rdata", 32),
    ("cv32e40p_aligner.sv", 115): ("pc_n", "hwlp_update_pc_i", "hwlp_addr_i", "hwlp_addr_q", 32),
    ("cv32e40p_id_stage.sv", 540): ("regfile_alu_waddr_id", "regfile_alu_waddr_mux_sel",
                                    "regfile_waddr_id", "regfile_addr_ra_id", 6),
    ("cv32e40p_mult.sv", 119): ("short_imm", "mulh_active_o", "mulh_imm", "imm_i", 5),
    ("cv32e40p_mult.sv", 121): ("short_signed", "mulh_active_o", "mulh_signed", "short_signed_i", 2),
}
CORE_REFUSALS = {
    ("cv32e40p_decoder.sv", 3005): "mux_type_disagreement",
    ("cv32e40p_decoder.sv", 3006): "unproven_exact_signal_identity_or_type",
    **{("cv32e40p_controller.sv", line): "mux_type_disagreement"
       for line in (569, 577, 583, 589, 595, 614, 535, 831, 840, 791, 799, 818)},
    **{("cv32e40p_controller.sv", line): "unproven_exact_signal_identity_or_type"
       for line in (1070, 1049, 1039, 1031, 1125, 1131)},
}
EXPECTED = {
    "core": (CORE, CORE_REFUSALS, 305),
    "alu": (ALU, {}, 31),
    "fixture": ({(FIXTURE.name, 8): ("scalar_o", "select_i", "x_i", "y_i", 1),
                 (FIXTURE.name, 9): ("mux_o", "select_i", "a_i", "b_i", 4)},
                {(FIXTURE.name, 11): "unsupported_mux_context"}, 2),
}


def verify(name, report, rows, ast):
    scope = {}
    for row in rows:
        expr = dereference(ast, row["non_conversion_ast_path"])
        if expr.get("kind") != "ConditionalOp":
            continue
        cond = expr.get("conditions", [])
        if (len(cond) == 1 and set(cond[0]) == {"expr"}
                and cond[0]["expr"].get("kind") == expr.get("left", {}).get("kind")
                == expr.get("right", {}).get("kind") == "NamedValue"):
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
        sel, yes, no = rhs["conditions"][0]["expr"], rhs["left"], rhs["right"]
        cand = row["candidate"]
        names = [e["symbol"].split(" ", 1)[1] for e in (lhs, sel, yes, no)]
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        for key, symbol, expr in zip(("target", "select", "when_true", "when_false"),
                                      names, (lhs, sel, yes, no)):
            assert cand[key]["signal"] == row["instance"] + "." + symbol
            assert cand[key]["type"] == expr["type"] == ("logic" if key == "select" else lhs["type"])
            assert cand[key]["bits_lsb_first"] == list(range(1 if key == "select" else width))
        assert cand["coordinates"] == [{"target_bit": i, "select_bit": 0, "true_bit": i, "false_bit": i}
                                       for i in range(width)]
        assert cand["table_input_order"] == ["select", "when_true", "when_false"]
        assert cand["binary_truth_table"] == {f"{s}{a}{b}": str(a if s else b)
                                              for s in range(2) for a in range(2) for b in range(2)}
        mask = (1 << width) - 1
        words = sorted({0, mask} | {1 << i for i in range(width)} | {mask ^ (1 << i) for i in range(width)})
        for s in range(2):
            for a in words:
                for b in words:
                    rebuilt = sum(int(cand["binary_truth_table"][
                        f"{s}{(a >> p['true_bit']) & 1}{(b >> p['false_bit']) & 1}"])
                                  << p["target_bit"] for p in cand["coordinates"])
                    assert rebuilt == (a if s else b)
                    comparisons += 1
        observed[site] = (*names, width)
        positions += width
    expected, expected_refused, remaining_count = EXPECTED[name]
    assert seen == set(scope)
    assert observed == expected and refused == expected_refused, (name, observed, refused)
    assert report["counts"] == {"sites": len(scope), "admitted": len(admitted), "refused": len(refused),
                               "output_coordinates": positions, "refusals_by_reason": dict(Counter(refused.values()))}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    remaining = [[r["ast_path"], r["instance"]] for r in rows if r["ast_path"] not in admitted]
    assert len(remaining) == remaining_count, (name, len(remaining))
    return {"sites": len(remaining), "path_instance_sha256": fingerprint(remaining)}, comparisons


def execute(out, reference, reports_root, pr164_reports_root=None, pr165_reports_root=None):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}}
    pr164_reports_root = pr164_reports_root or reports_root
    pr165_reports_root = pr165_reports_root or reports_root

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
            for number in range(157, 166):
                root = {164: pr164_reports_root, 165: pr165_reports_root}.get(number, reports_root)
                detail, lineage[str(number)] = sibling_case(root, number, name, hashes)
                reports[str(number)] = detail["fills"] if number == 160 else detail
            rows = reconcile(inventory, reports)["items"]
            previous_summary, = (pr165_reports_root / "pr165").glob("run-*/summary.json")
            prior = load(previous_summary)["cases"][name]["remaining"]
            assert prior == {"sites": len(rows),
                             "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}
        report = audit_muxes(ast, index, rows)
        remaining, comparisons = verify(name, report, rows, ast)
        detail = run / f"{name}.non-selection-mux.json"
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
        summary.update(status="passed", vectors=2048, output_checks=6144)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR166", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--pr164-reports-root", type=Path)
    parser.add_argument("--pr165-reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        prove(args.out, fixture=FIXTURE, top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference, args.reports_root, args.pr164_reports_root, args.pr165_reports_root)
