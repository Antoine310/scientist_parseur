"""Reconcile and publish the local non-selection catalog across PR157–175."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import INPUTS, file_sha
from rtlprep.non_selection_catalog import build_catalog
from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint, residual
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
# Frozen by independently transposing the archived/native decision rows.
EXPECTED = {
    "core": (2594, 2432, 162, 74, 927, "2f85d73f7ec012bccc1101acca9622621abef9b35c9730b70a520e625b42d475"),
    "alu": (133, 118, 15, 3, 13, "afc720fc76e3ca6debb627079eb5ee48464680d1bb7723abb909450f883f3518"),
}


def verify(design, catalog, census, reports, expected_catalogs=EXPECTED):
    # Reconstruct the independent long form (site, contract, verdict)
    # and compare it with the projection that is published per site.
    sites = {r["ast_path"]: r for r in census["items"]}
    expected = []
    for contract, evidence in reports.items():
        expected.extend((entry["ast_path"], contract, entry.get("reason"))
                        for entry in evidence["items"])
    actual = []
    signatures = []
    for item in catalog["items"]:
        path = item["ast_path"]
        original = sites.pop(path)
        assert original == {k: v for k, v in item.items() if k not in ("admission", "refusals")}
        decision = item["admission"]
        if decision is not None:
            actual.append((path, decision, None))
        actual.extend((path, rr["contract"], rr["reason"]) for rr in item["refusals"])
        signatures.append([path, item["instance"], decision,
                           [[rr["contract"], rr["reason"]] for rr in item["refusals"]]])
    assert not sites and set(actual) == set(expected) and len(actual) == len(expected) == len(set(expected))
    rows = catalog["items"]
    open_sites = [row for row in rows if row["admission"] is None]
    counts = catalog["counts"]
    assert {k: v for k, v in counts["admitted_by_contract"].items() if v} == Counter(
        contract for _, contract, reason in actual if reason is None)
    observed = (*[counts[k] for k in ("population", "admitted", "remaining",
                                     "remaining_with_refusal", "refusal_events")], fingerprint(signatures))
    assert observed == expected_catalogs[design], observed
    assert counts["remaining_without_refusal"] == sum(not row["refusals"] for row in open_sites)
    assert not catalog["historical_graph_promoted"] and catalog["new_historical_edges"] == 0
    return residual(open_sites)


def execute(out, reference, reports_root, *, pr=176, contracts=tuple(range(157, 176)),
            expected_catalogs=EXPECTED):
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
        inputs = {"alu": reference.parent / "alu",
                  "core": Path(diagnostics["core_reference_report"]).resolve().parent / "static"}
        previous, = (reports_root / f"pr{contracts[-1]}").glob("run-*/summary.json")
        predecessor = load(previous)
        for design, folder in inputs.items():
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            original, census_sha = sibling_case(reports_root, 156, design, hashes)
            reports, lineage = {}, {"156": census_sha}
            for number in contracts:
                key = str(number)
                detail, lineage[key] = sibling_case(reports_root, number, design, hashes)
                reports[key] = detail["fills"] if number == 160 else detail
            catalog = build_catalog(original, reports)
            catalog.update(input_sha256=hashes, sibling_detail_sha256=lineage)
            path = run / f"{design}.non-selection-catalog.json"
            path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
            remaining = verify(design, catalog, original, reports, expected_catalogs)
            assert remaining == predecessor["cases"][design]["remaining"]
            assert hashes == {key: file_sha(folder / key) for key in INPUTS}
            summary["cases"][design] = {
                "input_sha256": hashes, "sibling_detail_sha256": lineage, "detail_file": path.name,
                "detail_sha256": file_sha(path), "counts": catalog["counts"], "remaining": remaining,
            }
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"PR{pr}", summary["status"], "summary:", path)
    return path


def main(**options):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out, args.reference, args.reports_root, **options)


if __name__ == "__main__":
    main()
