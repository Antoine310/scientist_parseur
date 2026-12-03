"""Verify direct enum member sites on the PR160 residual and a real fixture."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_enum_candidates import audit_enum_values
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from rtlprep.non_selection_residuals import reconcile
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_non_selection_fill_pr160 import fingerprint, sibling_case
from scripts.run_non_selection_literals_pr157 import dereference, load
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "non_selection_enum_pr161"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
# Independent package/instance traversal of the certified #159 archive.
EXPECTED = {
    "alu": (6, 4, 8, "6c1b4cee0ea8249dcf7cdf2fc8684fbc42f93b676efb834f4066b828824ff981"),
    "core": (427, 270, 1386, "aa986ae91eab0bdeb3493da08ff7ce05387151b65d97a431877fb91e47db251f"),
}


def verify(name, report, before, ast):
    scope = {row["ast_path"]: row for row in before["items"] if row["non_conversion_kind"] == "NamedValue"}
    seen = set()
    observed = []
    fixture = {}
    refusals = {}
    for row in report["items"]:
        path = row["ast_path"]
        assert path not in seen and path in scope
        seen.add(path)
        assert {k: v for k, v in row.items() if k not in ("reason", "candidate")} == scope[path]
        assert ("candidate" in row) != ("reason" in row)
        if "reason" in row:
            refusals[row["source"]["line"]] = row["reason"]
            continue
        result = row["candidate"]
        node = dereference(ast, path)
        declaration_path = result["enum_declaration_ast_path"]
        member_path = result["enum_member_ast_path"]
        definition = dereference(ast, declaration_path)
        member = dereference(ast, member_path)
        assert member_path.rsplit("/", 2)[0] == declaration_path
        assert definition["kind"] == "EnumType" and member["kind"] == "EnumValue"
        assert node["right"]["symbol"] == f"{member['addr']} {member['name']}"
        size, encoding = member["value"].split("'")
        width = int(size)
        value = int(encoding[1:], {"b": 2, "o": 8, "d": 10, "h": 16}[encoding[0].lower()])
        assert definition["baseType"] == f"logic[{width - 1}:0]"
        assert result["member"]["member"] == member["name"] and result["member"]["value"] == value
        target = result["target"]
        title = node["left"]["symbol"].split(" ", 1)[1]
        assert target["signal"] == row["instance"] + "." + title
        assert target["base_type"] == definition["baseType"] and target["bits_lsb_first"] == list(range(width))
        assert result["values_lsb_first"] == list(reversed(f"{value:0{width}b}"))
        assert result["nonblocking"] is node["isNonBlocking"]
        observed.append([path, row["instance"], row["context"], title, target["enum_type"],
                         member["name"], member_path, width, value, node["isNonBlocking"]])
        fixture[row["source"]["line"]] = (title, member["name"], value)
    assert seen == set(scope)
    coordinates = sum(row[7] for row in observed)
    counts = report["counts"]
    assert (counts["sites"], counts["admitted"], counts["refused"], counts["value_coordinates"]) == (
        len(scope), len(observed), len(scope) - len(observed), coordinates)
    if name == "fixture":
        assert fixture == {15: ("command_o", "P_GO", 5), 20: ("sampled", "L_DONE", 2)}, fixture
        assert refusals == {16: "not_direct_named_enum_assignment", 17: "not_direct_named_enum_assignment",
                            18: "unsupported_enum_base", 21: "unproven_enum_member"}, refusals
    else:
        actual = (len(scope), len(observed), coordinates, fingerprint(observed))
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
        if name == "fixture":
            inventory, _ = audit_non_selection_inventory(ast, index, load(folder / INPUTS[2]))
            previous, source_hash = reconcile(inventory, {}), None
        else:
            report, source_hash = sibling_case(reports_root, 160, name, hashes)
            previous = report["remaining"]
        candidates = audit_enum_values(ast, index, previous)
        detail = run / f"{name}.non-selection-enum.json"
        detail.write_text(json.dumps(candidates, indent=2), encoding="utf-8")
        summary["cases"][name] = {
            "input_sha256": hashes, "pr160_detail_sha256": source_hash,
            "detail_file": detail.name, "detail_sha256": file_sha(detail),
            "counts": candidates["counts"],
        }
        admitted = verify(name, candidates, previous, ast)
        remaining = [[r["ast_path"], r["instance"]] for r in previous["items"] if r["ast_path"] not in admitted]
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
        summary.update(status="passed", output_checks=3)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR161", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
