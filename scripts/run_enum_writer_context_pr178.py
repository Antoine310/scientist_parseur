"""Reconcile observed writer ancestry for the exact targets of PR175."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.enum_writer_context import audit_writer_context
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
# Whole-AST walk by elaboration-local symbol identity, before implementation.
EXPECTED = {
    "cv32e40p_core.id_stage_i.controller_i.ctrl_fsm_ns": (
        70, 1, {"161": 55, "175": 12, "173": 1, None: 2},
        "599aa4d40ee75e0eab875b7c7955b097dbcf0c478153ebe7c4acc9381ce537d6"),
    "cv32e40p_core.id_stage_i.decoder_i.csr_op_o": (
        1, 1, {"175": 1}, "cef653090137f620369ee3bd4e0b94f44eadc53e0e7a8d5006f274cfb3f2a13c"),
}


def raw_writers(ast, symbols, admissions):
    result = defaultdict(list)
    todo = [("/design", ast["design"], None, [])]
    while todo:
        path, item, root, controls = todo.pop()
        if isinstance(item, list):
            todo.extend((path + f"/{i}", child, root, controls) for i, child in enumerate(item))
        elif isinstance(item, dict):
            kind = item.get("kind")
            if kind in ("ProceduralBlock", "ContinuousAssign"):
                root = (path, item.get("procedureKind", "continuous"))
                controls = []
            if kind == "Assignment":
                lhs = item.get("left", {})
                if lhs.get("kind") == "NamedValue" and lhs.get("symbol") in symbols:
                    result[symbols[lhs["symbol"]]].append([path, root, controls,
                                                         item["right"]["kind"], admissions.get(path)])
            for key, child in item.items():
                if not isinstance(child, (dict, list)):
                    continue
                extra = [(kind, key)] if kind in ("Conditional", "Case") else []
                escaped = key.replace("~", "~0").replace("/", "~1")
                todo.append((path + "/" + escaped, child, root, controls + extra))
    return result


def verify(design, report, ast, catalog, muxes):
    symbols = {dereference(ast, r["ast_path"])["left"]["symbol"]: r["candidate"]["target"]["signal"]
               for r in muxes["items"] if "candidate" in r}
    admissions = {r["ast_path"]: r["admission"] for r in catalog["items"]}
    expected = raw_writers(ast, symbols, admissions)
    found = {}
    observed_defaults = 0
    for target in report["targets"]:
        signal = target["target"]
        records = []
        for row in target["observed_direct_sites"]:
            path = row["ast_path"]
            scope = row["ancestry"]
            assert scope["interpretation"] == "syntax_only"
            assert row["catalog_receipt_present"] is (path in admissions)
            root = scope["process_ast_path"], row["context"]
            controls = []
            for control in scope["controls"]:
                at = control["ast_path"]
                node = dereference(ast, at)
                assert path.startswith(at + "/" + control["branch"] + "/")
                if control["kind"] == "Case":
                    assert dereference(ast, control["selector_ast_path"]) is node["expr"]
                    if control["branch"] == "items":
                        labels = dereference(ast, control["labels_ast_path"])
                        assert labels is node["items"][control["item_index"]]["expressions"]
                    else:
                        assert control["branch"] == "defaultCase" and "labels_ast_path" not in control
                        observed_defaults += 1
                else:
                    assert dereference(ast, control["condition_ast_path"]) is node["conditions"][0]["expr"]
                controls.append((control["kind"], control["branch"]))
            records.append([path, root, controls, row["rhs_kind"], row["local_admission"]])
        assert sorted(records) == sorted(expected.pop(signal))
        assert set(target["enum_mux_sites"]) == {r[0] for r in records if r[-1] == "175"}
        found[signal] = (len(records), len({r[1] for r in records}), dict(Counter(r[-1] for r in records)),
                         fingerprint(records))
    assert not expected and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["writer_completeness"] == report["priority"] == report["timing"] == "not_proven"
    assert found == (EXPECTED if design == "core" else {}), found
    assert (report["writer_site_count"], observed_defaults) == ((71, 8) if design == "core" else (0, 0))
    return {"target_count": len(found), "observed_writers": report["writer_site_count"],
            "default_ancestry_occurrences": observed_defaults, "writer_fingerprints": {k: v[-1] for k, v in found.items()}}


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
        census_path, = (reports_root / "pr102").glob("run-*/summary.json")
        census_summary = load(census_path)
        assert census_summary["status"] == "passed"
        for design, folder in folders.items():
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            old, = [r for r in census_summary["cases"] if r["name"] == design]
            assert old["input_sha256"] == hashes
            historical = census_path.parent / old["detail_file"]
            census = load(historical)
            muxes, m = sibling_case(reports_root, 175, design, hashes)
            catalog, c = sibling_case(reports_root, 176, design, hashes)
            assert catalog["sibling_detail_sha256"]["175"] == m
            ast = read_ast(folder / INPUTS[0])
            report = audit_writer_context(ast, load(folder / INPUTS[1]), census, catalog, muxes)
            path = run / f"{design}.enum-writer-context.json"
            path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": path.name, "detail_sha256": file_sha(path),
                "sibling_detail_sha256": {"102": file_sha(historical), "175": m, "176": c},
                **verify(design, report, ast, catalog, muxes),
            }
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR178", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root)
