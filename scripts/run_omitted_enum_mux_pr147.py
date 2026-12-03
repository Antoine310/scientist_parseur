"""Verify omitted enum muxes on a fixture and the pinned CV32E40P core."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_enum_mux_candidates import audit_omitted_enum_mux
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_enum_mux_pr147"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
ALIGNER = "cv32e40p_core.if_stage_i.aligner_i"
DECODER = "cv32e40p_core.id_stage_i.decoder_i"

# Independently transcribed from the pinned RTL and its enum declarations.
# owner, destination, input, selected indices, compare code, width, true/false names & values
CORE = {
    ("cv32e40p_aligner.sv", 223): (ALIGNER, "next_state", "branch_addr_i", (1,), 1, 3,
                                  ("BRANCH_MISALIGNED", 3), ("ALIGNED32", 0)),
    ("cv32e40p_decoder.sv", 2482): (DECODER, "alu_operator_o", "instr_rdata_i", (25,), 1, 7,
                                   ("ALU_PCKHI", 57), ("ALU_PCKLO", 56)),
    ("cv32e40p_decoder.sv", 2489): (DECODER, "alu_operator_o", "instr_rdata_i", (25,), 1, 7,
                                   ("ALU_PCKHI", 57), ("ALU_PCKLO", 56)),
    ("cv32e40p_decoder.sv", 2777): (DECODER, "csr_op", "instr_rdata_i", (15, 16, 17, 18, 19), 0, 2,
                                   ("CSR_OP_READ", 0), ("CSR_OP_SET", 2)),
    ("cv32e40p_decoder.sv", 2778): (DECODER, "csr_op", "instr_rdata_i", (15, 16, 17, 18, 19), 0, 2,
                                   ("CSR_OP_READ", 0), ("CSR_OP_CLEAR", 3)),
}
FIXTURE_ORACLE = {
    (FIXTURE.name, 17): (TOP, "next_state", "addr_i", (1,), 1, 3, ("MISALIGNED", 3), ("ALIGNED", 0)),
    (FIXTURE.name, 19): (TOP, "pack_a_o", "word_i", (25,), 1, 7, ("HIGH", 57), ("LOW", 56)),
    (FIXTURE.name, 20): (TOP, "pack_b_o", "word_i", (25,), 1, 7, ("HIGH", 57), ("LOW", 56)),
    (FIXTURE.name, 21): (TOP, "set_o", "word_i", (15, 16, 17, 18, 19), 0, 2, ("READ", 0), ("SET", 2)),
    (FIXTURE.name, 22): (TOP, "clear_o", "word_i", (15, 16, 17, 18, 19), 0, 2, ("READ", 0), ("CLEAR", 3)),
}


def dereference(ast, pointer):
    for key in pointer.split("/")[1:]:
        ast = ast[int(key)] if isinstance(ast, list) else ast[key.replace("~1", "/").replace("~0", "~")]
    return ast


def verify(ast, report, expected, refused):
    candidates = {}
    actual_refusals = {}
    for row in report["items"]:
        site = (Path(row["source"]["file"]).name, row["source"]["line"])
        assert site not in candidates and site not in actual_refusals
        assert row["historical_flat_assignment_id"] is None
        if "reason" in row:
            actual_refusals[site] = row["reason"]
            continue
        candidates[site] = row
    assert set(candidates) == set(expected), (set(candidates), set(expected))
    assert actual_refusals == refused, actual_refusals
    assert report["counts"] == {"sites": len(expected) + len(refused), "candidates": len(expected),
                                "refused": len(refused), "valuations": 70}
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    for site, row in candidates.items():
        owner, target, signal, coords, compare, width, yes, no = expected[site]
        result = row["candidate"]
        assert row["instance"] == owner and row["context"] == "AlwaysComb"
        assert result["target"]["signal"] == f"{owner}.{target}"
        assert result["target"]["bits_lsb_first"] == list(range(width))
        assert result["guard"] == {
            "kind": "selected_bit" if len(coords) == 1 else "selected_range_equality",
            "signal": f"{owner}.{signal}", "bits_lsb_first": list(coords), "compare_value": compare,
        }
        receipts = result["provenance"]
        enum = dereference(ast, receipts["enum_declaration_ast_path"])
        assert enum["kind"] == "EnumType" and enum["baseType"] == f"logic[{width - 1}:0]"
        for label, (name, value) in (("true", yes), ("false", no)):
            ref = dereference(ast, receipts["branch_ast_paths"][label])
            assert result["branches"][label]["member"] == name
            assert result["branches"][label]["value"] == value
            members = [x for x in enum["members"] if f"{x['addr']} {x['name']}" == ref["symbol"]]
            assert len(members) == 1 and members[0]["name"] == name
            number = members[0]["value"].partition("'")[2]
            assert int(number[1:], {"b": 2, "d": 10, "h": 16, "o": 8}[number[0]]) == value
        assert dereference(ast, receipts["target_ast_path"])["symbol"].split(" ", 1)[1] == target
        assert dereference(ast, receipts["selection_ast_path"])["value"]["symbol"].split(" ", 1)[1] == signal
        assert dereference(ast, result["control_path"]["process_ast_path"])["procedureKind"] == "AlwaysComb"
        table = result["truth_table"]
        assert [x["guard_encoding"] for x in table] == list(range(2 ** len(coords)))
        for encoding, entry in enumerate(table):
            actual = yes[1] if encoding == compare else no[1]
            assert entry["assigned_value"] == actual
            assert entry["branch"] == ("true" if encoding == compare else "false")
            assert entry["bits_lsb_first"] == [actual // (2 ** i) % 2 for i in range(width)]


def execute(out, reference=None, reports_root=None):
    out = out.resolve()
    for entry in load_lock():
        if out.is_relative_to((ROOT / entry["destination"]).resolve()):
            raise ValueError("output cannot be inside official RTL")
    if "official_sources" in out.parts:
        raise ValueError("output cannot be inside materialized official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    path = run / "summary.json"
    summary = {"status": "failed", "cases": {}, "sibling_comparison": "not_requested"}

    def case(name, folder, oracle, refused):
        inputs = {k: file_sha(folder / k) for k in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (json.loads((folder / k).read_text(encoding="utf-8")) for k in INPUTS[1:])
        report, omissions = audit_omitted_enum_mux(ast, index, graph)
        detail = run / f"{name}.omitted-enum-mux.json"
        detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": inputs, "detail_file": detail.name,
                                  "detail_sha256": file_sha(detail), "counts": report["counts"]}
        verify(ast, report, oracle, refused)
        if name == "core":
            flat = graph["bit_dependency_graph"]["counts"]
            assert tuple(flat[k] for k in ("assignments", "supported", "partial", "edges")) == (1199, 531, 668, 2842)
            assert omissions["counts"]["sites"] == 18 and omissions["counts"]["selection_receipts"] == 30
            if reports_root is not None:
                siblings = list((reports_root / "pr146").glob("run-*/summary.json"))
                assert len(siblings) == 1
                sibling = json.loads(siblings[0].read_text(encoding="utf-8"))
                sibling_detail = siblings[0].parent / sibling["detail_file"]
                assert sibling["status"] == "passed" and sibling["input_sha256"] == inputs
                assert file_sha(sibling_detail) == sibling["detail_sha256"]
                assert json.loads(sibling_detail.read_text(encoding="utf-8")) == omissions
                summary["sibling_comparison"] = "pr146_exact"
        assert inputs == {k: file_sha(folder / k) for k in INPUTS}

    try:
        if reports_root is not None and reference is None:
            raise ValueError("sibling comparison requires the common reference")
        fixture_dir = run / "fixture"
        extract(fixture_dir, TOP, [FIXTURE])
        case("fixture", fixture_dir, FIXTURE_ORACLE, {(FIXTURE.name, 23): "unsupported_condition_type"})
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diagnostics_report = json.loads(ref.read_text(encoding="utf-8"))
        assert diagnostics_report["status"] == "passed"
        core = Path(diagnostics_report["core_reference_report"]).parent / "static"
        case("core", core, CORE, {})
        simulation, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = simulation
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(simulation[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0), simulation
        summary["vectors"] = 512
        summary["output_checks"] = 2560
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR147", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
