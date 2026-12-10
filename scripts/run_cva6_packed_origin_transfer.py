"""Transfer the packed origin analysis to the official CVA6 compressed decoder."""
import argparse
import json
from pathlib import Path

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.composed_packed_casts import audit_packed_casts
from scripts.oracle_cva6_packed_origins import check_ports, model_atom, source_oracle
from scripts.run_cva6_compressed_decoder import (
    CONFIGURATION, PINNED_SOURCES, UPSTREAM_COMMIT, WRAPPER, verify_pinned_sources,
)
from scripts.run_integral_conversion_chains import ROOT, load, simulate_fixture

BENCH = ROOT / "tests/fixtures/cva6/packed_addi4spn_tb.sv"


def run(root, reports, out):
    out = out.resolve()
    if out.is_relative_to(root.resolve()) or out.is_relative_to(reports.resolve()):
        raise ValueError("use a new report directory outside the sources and input reports")
    sources, status = verify_pinned_sources(root)
    assert status == "verified_exact_commit"
    original = load(reports / "cva6_compressed_decoder_report.json")
    assert original["upstream_commit"] == UPSTREAM_COMMIT and original["configuration"] == CONFIGURATION
    assert original["source_integrity"] == "verified_pinned_git_blobs"
    hashes = {k: file_sha(reports / k) for k in INPUTS}
    ast = read_ast(reports / INPUTS[0])
    index, graph = (load(reports / k) for k in INPUTS[1:])
    census = audit_capture(ast, index, graph)
    rows = [r for r in census["items"] if r["rhs_kind"] == "Concatenation"]
    assert len(rows) == 51 and all(r["lhs_kind"] == "NamedValue" for r in rows)
    report = audit_packed_casts(ast, index, rows)
    oracle = source_oracle(sources[-1].read_text(), sources[2].read_text())
    seen = set()
    for item in report["items"]:
        location = item["source"]["line"]
        assert location not in seen
        seen.add(location)
        if location == 708:
            assert item["reason"] == "unsupported_packed_rhs_node"
            continue
        candidate = item["candidate"]
        assert candidate["target"]["signal"].endswith(".decoder_i.instr_o")
        assert [p["target_bit"] for p in candidate["positions_lsb_first"]] == list(range(32))
        assert [model_atom(p["origin"]) for p in candidate["positions_lsb_first"]] == oracle[location]
    assert seen == oracle.keys() | {708}
    assert report["counts"] == {"sites": 51, "admitted": 50, "refused": 1,
                                "source_coordinates": 541, "constant_coordinates": 1059, "zero_coordinates": 0}
    out.mkdir(parents=True)
    metadata, log = simulate_fixture(out, WRAPPER, BENCH, dependencies=sources)
    simulations = check_ports(log, oracle[57])
    verify_pinned_sources(root)
    assert hashes == {k: file_sha(reports / k) for k in INPUTS}
    detail = out / "packed-origins.json"
    detail.write_text(json.dumps(report, indent=2) + "\n")
    receipt = {"status": "passed", "upstream_commit": UPSTREAM_COMMIT, "configuration": CONFIGURATION,
               "inputs": hashes, "official_git_blobs": dict(PINNED_SOURCES),
               "report_sha256": file_sha(detail), "counts": report["counts"],
               "simulation": {**metadata, **simulations, "trace_sha256": file_sha(out / "simulation.log")}}
    (out / "summary.json").write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-root", "reports", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.source_root, args.reports, args.out)


if __name__ == "__main__":
    main()
