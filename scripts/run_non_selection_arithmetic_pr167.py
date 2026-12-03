"""Replay the exact PR166 residual and verify modular arithmetic independently."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_arithmetic_candidates import audit_arithmetic
from rtlprep.non_selection_residuals import reconcile
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_arithmetic_pr167"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Oracle from PR166 archive 15739618198, confirmed on final 15744716794.
ALU = {
    ("cv32e40p_alu.sv", 772): ("Subtract", "fl1_result", 31, "ff1_result", 5),
    ("cv32e40p_alu.sv", 186): ("Add", "adder_round_result", "adder_result", "adder_round_value", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_if_stage.sv", 167): ("Add", "branch_addr_n", "pc_id_o", 4, 32),
    ("cv32e40p_prefetch_controller.sv", 234): ("Subtract", "next_cnt", "cnt_q", 1, 2),
    ("cv32e40p_prefetch_controller.sv", 237): ("Add", "next_cnt", "cnt_q", 1, 2),
    ("cv32e40p_prefetch_controller.sv", 339): ("Subtract", "next_flush_cnt", "flush_cnt_q", 1, 2),
    ("cv32e40p_prefetch_controller.sv", 331): ("Subtract", "next_flush_cnt", "cnt_q", 1, 2),
    ("cv32e40p_aligner.sv", 63): ("Add", "pc_plus2", "pc_q", 2, 32),
    ("cv32e40p_aligner.sv", 64): ("Add", "pc_plus4", "pc_q", 4, 32),
    ("cv32e40p_id_stage.sv", 580): ("Add", "jump_target", "regfile_data_ra_id", "imm_i_type", 32),
    ("cv32e40p_id_stage.sv", 575): ("Add", "jump_target", "pc_id_i", "imm_uj_type", 32),
    ("cv32e40p_id_stage.sv", 576): ("Add", "jump_target", "pc_id_i", "imm_sb_type", 32),
    ("cv32e40p_id_stage.sv", 579): ("Add", "jump_target", "regfile_data_ra_id", "imm_i_type", 32),
    ("cv32e40p_load_store_unit.sv", 426): ("Subtract", "next_cnt", "cnt_q", 1, 2),
    ("cv32e40p_load_store_unit.sv", 429): ("Add", "next_cnt", "cnt_q", 1, 2),
}
EXPECTED = {
    "core": (CORE, {}, 290, "9f0555b22c9b6972e1b2488ac298ba4848e19a4e43cc348a672f19fded1795bf"),
    "alu": (ALU, {}, 29, None),
    "fixture": ({(FIXTURE.name, 6): ("Add", "sum_o", "a_i", "b_i", 4),
                 (FIXTURE.name, 7): ("Add", "inc_o", "a_i", 1, 4),
                 (FIXTURE.name, 8): ("Subtract", "dec_o", "a_i", 1, 4),
                 (FIXTURE.name, 9): ("Subtract", "rev_o", 15, "a_i", 4)},
                {(FIXTURE.name, 10): "unsupported_arithmetic_context"}, None, None),
}


def verify(name, report, rows, ast):
    scope = {}
    for row in rows:
        e = dereference(ast, row["non_conversion_ast_path"])
        if e.get("kind") != "BinaryOp" or e.get("op") not in ("Add", "Subtract"):
            continue
        a, b = e["left"], e["right"]
        kinds = [v["kind"] if v["kind"] != "Conversion" else
                 v.get("operand", {}).get("kind") for v in (a, b)]
        # A conversion of a named signal is explicitly outside this contract.
        if (all(k in ("NamedValue", "IntegerLiteral") for k in kinds)
                and any(v["kind"] == "NamedValue" for v in (a, b))
                and all(v["kind"] != "Conversion" or v["operand"]["kind"] == "IntegerLiteral" for v in (a, b))):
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
        c = row["candidate"]
        width = 1 if lhs["type"] == "logic" else int(lhs["type"].split("[")[1].split(":")[0]) + 1
        names = []
        for key, e in (("target", lhs), ("left", rhs["left"]), ("right", rhs["right"])):
            v = c[key]
            if e["kind"] == "NamedValue":
                symbol = e["symbol"].split(" ", 1)[1]
                assert v["signal"] == row["instance"] + "." + symbol
                assert v["type"] == e["type"] == lhs["type"]
                assert v["bits_lsb_first"] == list(range(width))
                names.append(symbol)
            else:
                leaf = e.get("operand", e)
                token = leaf["value"]
                if "'" in token:
                    _, digits = token.split("'")
                    value = int(digits[1:], {"b":2,"o":8,"d":10,"h":16}[digits[0].lower()])
                else:
                    value = int(token)
                assert v["constant"] == value and v["source_literal"] == token
                assert v["bits_lsb_first"] == [(value >> i) & 1 for i in range(width)]
                names.append(value)
        sub = rhs["op"] == "Subtract"
        assert c["operator"] == rhs["op"] and c["modulus"] == 1 << width
        assert c["width"] == width and c["initial_carry"] == int(sub) and c["invert_right_bits"] == sub
        assert c["final_carry"] == "discarded"
        assert c["coordinates"] == [{"target_bit": i, "left_position": i, "right_position": i,
                                     "carry_in": i, "carry_out": i+1} for i in range(width)]
        assert c["full_adder_table"] == {f"{a}{b}{k}": {"sum": a ^ b ^ k,
            "carry": int((a and b) or (a and k) or (b and k))} for a in range(2) for b in range(2) for k in range(2)}
        mask = (1 << width) - 1
        words = sorted({0, mask} | {1 << i for i in range(width)} | {mask ^ (1 << i) for i in range(width)})
        for a in ([names[1]] if isinstance(names[1], int) else words):
            for b in ([names[2]] if isinstance(names[2], int) else words):
                carry = c["initial_carry"]
                result = 0
                for p in c["coordinates"]:
                    x = (a >> p["left_position"]) & 1
                    y = ((b >> p["right_position"]) & 1) ^ c["invert_right_bits"]
                    t = c["full_adder_table"][f"{x}{y}{carry}"]
                    result |= t["sum"] << p["target_bit"]
                    carry = t["carry"]
                assert result == (a-b if sub else a+b) & mask
                comparisons += 1
        observed[site] = (rhs["op"], *names, width)
        positions += width
    expected, expected_refused, remaining_count, digest = EXPECTED[name]
    assert seen == set(scope)
    assert observed == expected and refused == expected_refused, (name, observed, refused)
    assert report["counts"] == {"sites": len(scope), "admitted": len(admitted), "refused": len(refused),
                               "output_coordinates": positions, "refusals_by_reason": dict(Counter(refused.values()))}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    remaining = [[r["ast_path"], r["instance"]] for r in rows if r["ast_path"] not in admitted]
    if remaining_count is not None:
        assert len(remaining) == remaining_count
    if digest is not None:
        assert fingerprint(remaining) == digest
    return {"sites": len(remaining), "path_instance_sha256": fingerprint(remaining)}, comparisons


def execute(out, reference, reports_root, pr164_reports_root=None, pr165_reports_root=None, pr166_reports_root=None):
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
    pr166_reports_root = pr166_reports_root or reports_root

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
            for number in range(157, 167):
                root = {164: pr164_reports_root, 165: pr165_reports_root, 166: pr166_reports_root}.get(number, reports_root)
                detail, lineage[str(number)] = sibling_case(root, number, name, hashes)
                reports[str(number)] = detail["fills"] if number == 160 else detail
            rows = reconcile(inventory, reports)["items"]
            previous_summary, = (pr166_reports_root / "pr166").glob("run-*/summary.json")
            prior = load(previous_summary)["cases"][name]["remaining"]
            assert prior == {"sites": len(rows),
                             "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}
        report = audit_arithmetic(ast, index, rows)
        remaining, comparisons = verify(name, report, rows, ast)
        detail = run / f"{name}.non-selection-arithmetic.json"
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
        summary.update(status="passed", vectors=512, output_checks=2048)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR167", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--pr164-reports-root", type=Path)
    parser.add_argument("--pr165-reports-root", type=Path)
    parser.add_argument("--pr166-reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        prove(args.out, fixture=FIXTURE, top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference, args.reports_root, args.pr164_reports_root, args.pr165_reports_root, args.pr166_reports_root)
