"""Check packed bit origins on the CV32E40P residual and an exhaustive fixture."""
import argparse
from itertools import product
import json
from pathlib import Path

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.composed_packed_casts import audit_packed_casts
from scripts.oracle_non_selection_literal_mux_pr168 import residual
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_integral_conversion_chains import ROOT, identity, load, simulate_fixture

TOP = "composed_packed_cast_positions"
FIXTURE = ROOT / f"tests/fixtures/{TOP}.sv"
BENCH = FIXTURE.with_stem(FIXTURE.stem + "_tb")
OUTPUTS = {
    "sign_wide": [("b", 2), ("a", 4), *([("a", 5)] * 6)],
    "zero_wide": [("b", 2), ("a", 4), ("a", 5), *([None] * 5)],
    "trimmed": [("b", 2), ("b", 1)],
}
POST = {
    "core": {"sites": 148, "path_instance_sha256": "333e3fd78cfd171a00333bbdbc356e2645b933bfa1d6f1ad2850eacfd6fc7e32"},
    "alu": {"sites": 14, "path_instance_sha256": "2a21692c04e8098690439e020b4f2e81380ec483619201aee9926b0358d9db27"},
}


def coordinates(candidate):
    rows = candidate["positions_lsb_first"]
    assert [row["target_bit"] for row in rows] == candidate["target"]["bits_lsb_first"]
    result = []
    for row in rows:
        bit = row["origin"]
        if bit["kind"] == "local_zero":
            assert bit == {"kind": "local_zero"}
            result.append(None)
        else:
            assert bit["kind"] == "bit" and bit["ast_path"].startswith("/")
            assert list(bit["outer_packed_indices"]) == []
            result.append((bit["signal"].rsplit(".", 1)[-1], bit["bit"]))
    return result


def compare_fixture_trace(log, report):
    expected_rows = list(product(range(16), repeat=2))
    records = [tuple(map(int, row.split()[1:])) for row in log.splitlines() if row.startswith(b"POSITIONS ")]
    assert [row[:2] for row in records] == expected_rows
    admitted = {i["candidate"]["target"]["signal"].rsplit(".", 1)[1]: coordinates(i["candidate"])
                for i in report["items"] if "candidate" in i}
    assert admitted == OUTPUTS
    assert [i["reason"] for i in report["items"] if "reason" in i] == ["nonliteral_selection"]
    for a, b, signed, unsigned, trunc in records:
        joined = 2 * ((a >> 1) & 3) + ((b >> 1) & 1)
        assert (signed, unsigned, trunc) == (joined if joined < 4 else joined + 248, joined, (b >> 1) & 3)
        sources = {("a", k): (a >> (k - 3)) & 1 for k in range(3, 7)}
        sources.update({("b", k): (b >> (3 - k)) & 1 for k in range(4)})
        values = [sum(sources.get(origin, 0) << bit for bit, origin in enumerate(admitted[name]))
                  for name in ("sign_wide", "zero_wide", "trimmed")]
        assert values == [signed, unsigned, trunc]
    return len(records)


def run(out, summary_path, literal_dir, inputs):
    out = out.resolve()
    if any(out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()):
        raise ValueError("use a new report directory outside the official RTL checkouts")
    out.mkdir(parents=True)
    predecessor = load(summary_path)
    literals = load(literal_dir / "summary.json")
    assert predecessor["status"] == literals["status"] == "passed"
    results = {}
    for design, folder in inputs.items():
        meta = predecessor["cases"][design]
        prior = literals["cases"][design]
        hashes = {key: file_sha(folder / key) for key in INPUTS}
        assert hashes == meta["input_sha256"] == prior["input_sha256"]
        path = summary_path.parent / meta["detail_file"]
        literal_path = literal_dir / f"{design}.json"
        assert file_sha(path) == meta["detail_sha256"] == prior["parent_catalog_sha256"]
        assert file_sha(literal_path) == prior["detail_sha256"]
        previously_admitted = {r["ast_path"] for r in load(literal_path)["items"] if "candidate" in r}
        remaining = [row for row in load(path)["items"]
                     if row["admission"] is None and row["ast_path"] not in previously_admitted]
        assert residual(remaining) == prior["after"]
        scope = [row for row in remaining if row["non_conversion_kind"] == "Call"]
        row, = scope
        assert identity(row) == ("cv32e40p_alu.sv", 261)
        ast = read_ast(folder / INPUTS[0])
        report = audit_packed_casts(ast, load(folder / INPUTS[1]), scope)
        observed, = report["items"]
        model = observed["candidate"]
        assert model["target"]["signal"].rsplit(".", 1)[1] == "clpx_shift_ex"
        assert coordinates(model) == [("clpx_shift_i", 0), ("clpx_shift_i", 1), *([None] * 14)]
        assert [step["mode"] for step in model["stages"]] == ["$unsigned", "zero_extend"]
        after = residual([entry for entry in remaining if entry["ast_path"] != row["ast_path"]])
        assert after == POST[design]
        assert hashes == {key: file_sha(folder / key) for key in INPUTS}
        detail = out / f"{design}.json"
        detail.write_text(json.dumps(report, indent=2) + "\n")
        results[design] = {"input_sha256": hashes, "before": prior["after"], "after": after,
                           "counts": report["counts"], "detail_sha256": file_sha(detail)}
    directory = out / "fixture"
    graph, index = extract(directory, TOP, [FIXTURE])
    ast = read_ast(directory / INPUTS[0])
    rows = audit_capture(ast, index, graph)["items"]
    assert len(rows) == 4
    report = audit_packed_casts(ast, index, rows)
    simulation, log = simulate_fixture(out, FIXTURE, BENCH)
    vectors = compare_fixture_trace(log, report)
    detail = out / "fixture.json"
    detail.write_text(json.dumps(report, indent=2) + "\n")
    receipt = {"status": "passed", "cases": results, "fixture": report["counts"],
               "fixture_detail_sha256": file_sha(detail),
               "simulation": {**simulation, "vectors": vectors, "outputs": 3 * vectors}}
    (out / "summary.json").write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog-summary", "literal-dir", "core", "alu", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.catalog_summary, args.literal_dir, {"core": args.core, "alu": args.alu})


if __name__ == "__main__":
    main()
