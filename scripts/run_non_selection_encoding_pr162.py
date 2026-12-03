"""Reconcile and verify direct package enum encodings on the PR161 residual."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_enum_encodings import audit_encodings
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_encoding_pr162"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
EXPECTED = {
    "alu": (0, 0, 0, "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"),
    "core": (97, 96, 330, "e7d1c85dcc123598b2584fa74285c34fc10b7a9c9bfddf4f5fa46f22d48afd6e"),
}


def verify(name, report, rows, ast):
    eligible = {r["ast_path"]: r for r in rows if r["rhs_kind"] == "Conversion"
                and r["non_conversion_kind"] == "NamedValue" and len(r["conversions"]) == 1}
    seen = set()
    observed = []
    fixture = {}
    refusals = {}
    for row in report["items"]:
        path = row["ast_path"]
        assert path in eligible and path not in seen
        assert {k: v for k, v in row.items() if k not in ("reason", "candidate")} == eligible[path]
        seen.add(path)
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            refusals[row["source"]["line"]] = row["reason"]
            continue
        node = dereference(ast, path)
        leaf = node["right"]["operand"]
        result = row["candidate"]
        member_path = result["enum_member_ast_path"]
        declaration = dereference(ast, result["enum_declaration_ast_path"])
        member = dereference(ast, member_path)
        assert member_path.rsplit("/", 2)[0] == result["enum_declaration_ast_path"]
        assert declaration["kind"] == "EnumType" and member["kind"] == "EnumValue"
        assert leaf["symbol"] == f"{member['addr']} {member['name']}"
        size, encoding = member["value"].split("'")
        width = int(size)
        value = int(encoding[1:], {"b": 2, "o": 8, "d": 10, "h": 16}[encoding[0].lower()])
        assert result["enum_value"] == member["name"] and result["value"] == value
        assert result["enum_type"] == leaf["type"].split(" ", 1)[1]
        target = result["target"]
        title = node["left"]["symbol"].split(" ", 1)[1]
        assert declaration["baseType"] == target["type"] == node["left"]["type"] == node["right"]["type"]
        assert target["signal"] == row["instance"] + "." + title
        assert target["bits_lsb_first"] == list(range(width))
        assert result["values_lsb_first"] == [int(b) for b in reversed(f"{value:0{width}b}")]
        observed.append([path, row["instance"], row["context"], title, result["enum_type"],
                         member["name"], member_path, width, value, node["isNonBlocking"]])
        fixture[row["source"]["line"]] = (title, member["name"], value)
    assert seen == set(eligible)
    counts = report["counts"]
    coordinates = sum(row[7] for row in observed)
    assert (counts["sites"], counts["admitted"], counts["refused"], counts["value_coordinates"]) == (
        len(eligible), len(observed), len(eligible) - len(observed), coordinates)
    if name == "fixture":
        assert fixture == {12: ("encoded_o", "EA", 5), 13: ("encoded_o", "EB", 2)}, fixture
        assert refusals == {15: "enum_result_layout_disagreement"}, refusals
    else:
        actual = (len(eligible), len(observed), coordinates, fingerprint(observed))
        assert actual == EXPECTED[name], (actual, report["counts"])
    return {row[0] for row in observed}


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
            enums, lineage["161"] = sibling_case(reports_root, 161, name, hashes)
            previous = report["remaining"]["items"]
            covered = {r["ast_path"] for r in enums["items"] if "candidate" in r}
            assert covered <= {r["ast_path"] for r in previous}
            rows = [r for r in previous if r["ast_path"] not in covered]
        report = audit_encodings(ast, index, rows)
        detail = run / f"{name}.non-selection-encoding.json"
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
        summary.update(status="passed", output_checks=2)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR162", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
