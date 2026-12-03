"""Verify direct width changes on the shared RTL reference and a binary fixture."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_resize_candidates import audit_resizes
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_resize_pr163"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Extracted independently from the #159 archive after the enum and fill partition.
EXPECTED = {
    "alu": (0, {}),
    "core": (14, {
        422: ("data_sign_extension_o", "logic[1:0]", "bit[0:0]", 1),
        521: ("csr_rdata_int", "logic[31:0]", "logic[15:0]", "tinfo_types"),
        1484: ("atop_ex_o", "logic[5:0]", "bit[4:0]", 0),
    }),
}


def bounds(typ):
    match = re.search(r"\[(\d+):(\d+)\]$", typ)
    return (int(match[1]), int(match[2])) if match else (0, 0)


def verify(name, report, rows, ast):
    scope = {r["ast_path"]: r for r in rows if r["rhs_kind"] == "Conversion"
             and r["non_conversion_kind"] in ("IntegerLiteral", "NamedValue") and len(r["conversions"]) == 1}
    seen, admitted = set(), set()
    observed = {}
    refusals = {}
    pairs = zeros = literals = 0
    for row in report["items"]:
        path = row["ast_path"]
        assert path in scope and path not in seen
        assert {k: v for k, v in row.items() if k not in ("reason", "candidate")} == scope[path]
        seen.add(path)
        assert ("candidate" in row) != ("reason" in row)
        line = row["source"]["line"]
        if "reason" in row:
            refusals[line] = row["reason"]
            continue
        admitted.add(path)
        node = dereference(ast, path)
        lhs, leaf = node["left"], node["right"]["operand"]
        cand = row["candidate"]
        target = lhs["symbol"].split(" ", 1)[1]
        assert cand["target"]["signal"] == row["instance"] + "." + target
        assert cand["nonblocking"] is node["isNonBlocking"]
        dhi, dlo = bounds(lhs["type"])
        shi, slo = bounds(leaf["type"])
        assert cand["target"]["bits_lsb_first"] == list(range(dlo, dhi + 1))
        dw, sw = dhi - dlo + 1, shi - slo + 1
        signed = " signed" in leaf["type"]
        assert dw != sw
        mode = "truncate_msb" if sw > dw else "sign_extend" if signed else "zero_extend"
        assert cand["mode"] == mode
        if leaf["kind"] == "NamedValue":
            assert "values_lsb_first" not in cand
            source = leaf["symbol"].split(" ", 1)[1]
            assert cand["source"]["signal"] == row["instance"] + "." + source
            expected = [(j, slo + j - dlo) for j in range(dlo, min(dhi + 1, dlo + sw))]
            if mode == "sign_extend":
                expected.extend((j, shi) for j in range(dlo + sw, dhi + 1))
            fill = list(range(dlo + sw, dhi + 1)) if mode == "zero_extend" else []
            assert [(r["target_bit"], r["source_bit"]) for r in cand["pairs"]] == expected
            assert cand["zero_fill_bits"] == fill
            pairs += len(expected)
            zeros += len(fill)
        else:
            width, encoded = leaf["value"].split("'")
            source = int(encoded[1:], {"b": 2, "o": 8, "d": 10, "h": 16}[encoded[0].lower()])
            assert int(width) == sw and cand["source_literal_type"] == leaf["type"]
            expected = f"{source % (1 << dw):0{dw}b}"[::-1]
            assert cand["values_lsb_first"] == list(expected)
            literals += dw
        observed[line] = (target, lhs["type"], leaf["type"], source)
    assert seen == set(scope) and len(observed) == len(admitted)
    counts = report["counts"]
    assert tuple(counts[k] for k in ("sites", "admitted", "refused", "named_pairs",
                                    "zero_fill_coordinates", "literal_coordinates")) == (
        len(scope), len(admitted), len(scope) - len(admitted), pairs, zeros, literals)
    if name == "fixture":
        assert {v[0] for v in observed.values()} == {"zero_o", "sign_o", "low_o", "literal_o"}, (observed, refusals)
        assert not refusals
        mixed, = [r for r in rows if r["source"]["line"] == 15]
        assert mixed["ast_path"] not in scope
        assert [c["serialized_type"] for c in mixed["conversions"]] == ["logic[8:0]", "logic signed[8:0]"]
        assert (pairs, zeros, literals) == (18, 4, 8)
    else:
        assert (len(scope), observed) == EXPECTED[name], (len(scope), observed, refusals)
    return admitted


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
        index = load(folder / INPUTS[1])
        lineage = {}
        if name == "fixture":
            inventory, _ = audit_non_selection_inventory(ast, index, load(folder / INPUTS[2]))
            rows = inventory["items"]
        else:
            report, lineage["160"] = sibling_case(reports_root, 160, name, hashes)
            rows = report["remaining"]["items"]
            for number in (161, 162):
                earlier, lineage[str(number)] = sibling_case(reports_root, number, name, hashes)
                paths = {r["ast_path"] for r in earlier["items"] if "candidate" in r}
                assert paths <= {r["ast_path"] for r in rows}
                rows = [r for r in rows if r["ast_path"] not in paths]
        report = audit_resizes(ast, index, rows)
        detail = run / f"{name}.non-selection-resize.json"
        detail.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "sibling_detail_sha256": lineage,
            "detail_file": detail.name, "detail_sha256": file_sha(detail),
            "counts": report["counts"],
        }
        admitted = verify(name, report, rows, ast)
        remaining = [[r["ast_path"], r["instance"]] for r in rows if r["ast_path"] not in admitted]
        summary["cases"][name]["remaining"] = {"sites": len(remaining), "path_instance_sha256": fingerprint(remaining)}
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
        summary.update(status="passed", vectors=64, output_checks=256)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR163", summary["status"], "summary:", path)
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
