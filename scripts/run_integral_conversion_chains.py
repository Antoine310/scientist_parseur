"""Reconcile local literal chains with the pinned PR180 residual and real Slang."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.integral_conversion_chains import audit_literal_chains
from rtlprep.non_selection_inventory import audit_non_selection_inventory
from scripts.oracle_non_selection_literal_mux_pr168 import residual
from scripts.run_analysis_budgets_pr62 import extract
from scripts.rtl_fixtures import load_lock

ROOT = Path(__file__).resolve().parents[1]
TOP = "integral_conversion_chains"
FIXTURE = ROOT / f"tests/fixtures/{TOP}.sv"
BENCH = FIXTURE.with_stem(FIXTURE.stem + "_tb")
CORE = {
    **{("cv32e40p_decoder.sv", line): ("illegal_insn_o", 1, 1)
       for line in (1164, 1172, 1216, 1220, 1225, 1228, 1234)},
    ("cv32e40p_id_stage.sv", 1406): ("hwlp_valid", 1, 0),
    ("cv32e40p_id_stage.sv", 1407): ("hwlp_we_masked", 3, 0),
    ("cv32e40p_id_stage.sv", 1411): ("hwlp_regid", 1, 0),
    ("cv32e40p_cs_registers.sv", 1269): ("tmatch_control_exec_q", 1, 0),
}
POST = {
    "core": {"sites": 149, "path_instance_sha256": "33292e04cd39aa3eb7cfeef80ac569cad6223c3c602fa79009376457ba224996"},
    "alu": {"sites": 15, "path_instance_sha256": "3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74"},
}
GOLD_FIXTURE = {
    (FIXTURE.name, 8): ("plain", 1, 1),
    (FIXTURE.name, 9): ("narrow", 3, 5),
    (FIXTURE.name, 10): ("sign_wide", 8, 255),
    (FIXTURE.name, 11): ("zero_wide", 8, 15),
}
FIXTURE_REFUSAL = {12: "conversion_state_width_or_signedness_changed"}


def load(path):
    return json.loads(path.read_bytes())


def identity(row):
    return Path(row["source"]["file"]).name, row["source"]["line"]


def verify(report, remaining, gold, refusals):
    expected = {row["ast_path"]: row for row in remaining
                if row["non_conversion_kind"] == "IntegerLiteral" and len(row["conversions"]) >= 2}
    assert not report["historical_graph_promoted"]
    assert report["functional_influence"] == "not_proven"
    observed, rejected, admitted = {}, {}, set()
    for row in report["items"]:
        path = row["ast_path"]
        original = {key: value for key, value in row.items() if key not in ("candidate", "reason")}
        assert expected.pop(path) == original
        if "reason" in row:
            rejected[identity(row)[1]] = row["reason"]
            continue
        admitted.add(path)
        candidate = row["candidate"]
        target = candidate["target"]
        bits = candidate["values_lsb_first"]
        assert all(bit in ("0", "1") for bit in bits)
        assert len(bits) == len(target["bits_lsb_first"])
        observed[identity(row)] = (target["signal"].rsplit(".", 1)[-1],
                                   len(bits), int("".join(bits[::-1]), 2))
    assert not expected and observed == gold and rejected == refusals, (observed, rejected)
    assert report["counts"] == {"admitted": len(gold), "refused": len(refusals),
                                "value_coordinates": sum(n for _, n, _ in gold.values()),
                                "sites": len(gold) + len(refusals)}
    return admitted


def fixture_case(out):
    directory = out / "fixture"
    graph, index = extract(directory, TOP, [FIXTURE])
    ast = read_ast(directory / INPUTS[0])
    inventory, _ = audit_non_selection_inventory(ast, index, graph)
    report = audit_literal_chains(ast, index, inventory["items"])
    verify(report, inventory["items"], GOLD_FIXTURE, FIXTURE_REFUSAL)
    simulation, log = simulate_fixture(out, FIXTURE, BENCH)
    assert [row for row in log.splitlines() if row.startswith(b"CONVERSIONS ")] == [b"CONVERSIONS 1 5 ff 0f ff"]
    return report, {**simulation, "output_checks": 5}


def simulate_fixture(out, fixture, bench, *, dependencies=()):
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    assert version.startswith("Verilator 5.040 ")
    with TemporaryDirectory(prefix="conversion-verilator-", dir=out) as build:
        proc = subprocess.run(["verilator", "--binary", "--timing", "-Wno-fatal", "-j", "2",
                               "--top-module", bench.stem, "--Mdir", build, "-o", "probe",
                               *map(str, dependencies), str(fixture), str(bench)], capture_output=True, timeout=150)
        (out / "simulation-build.log").write_bytes(proc.stdout + proc.stderr)
        proc.check_returncode()
        proc = subprocess.run([str(Path(build) / "probe")], capture_output=True, timeout=20)
        (out / "simulation.log").write_bytes(proc.stdout + proc.stderr)
        proc.check_returncode()
    return {"tool": version, "fixture_sha256": file_sha(fixture), "bench_sha256": file_sha(bench)}, proc.stdout


def run(out, summary_path, inputs):
    out = out.resolve()
    if any(out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()):
        raise ValueError("use a new report directory outside the official RTL checkouts")
    out.mkdir(parents=True)
    predecessor = load(summary_path)
    assert predecessor["status"] == "passed"
    results = {}
    for design, gold in (("core", CORE), ("alu", {})):
        folder = inputs[design]
        meta = predecessor["cases"][design]
        hashes = {key: file_sha(folder / key) for key in INPUTS}
        assert hashes == meta["input_sha256"]
        path = summary_path.parent / meta["detail_file"]
        assert file_sha(path) == meta["detail_sha256"]
        catalog = load(path)
        assert catalog["input_sha256"] == hashes
        remaining = [row for row in catalog["items"] if row["admission"] is None]
        assert len({row["ast_path"] for row in remaining}) == len(remaining)
        assert residual(remaining) == meta["remaining"]
        ast = read_ast(folder / INPUTS[0])
        report = audit_literal_chains(ast, load(folder / INPUTS[1]), remaining)
        admitted = verify(report, remaining, gold, {})
        post = residual([row for row in remaining if row["ast_path"] not in admitted])
        assert post == POST[design]
        assert hashes == {key: file_sha(folder / key) for key in INPUTS}
        detail = out / f"{design}.json"
        detail.write_text(json.dumps(report, indent=2) + "\n")
        results[design] = {"input_sha256": hashes, "parent_catalog_sha256": file_sha(path),
                           "detail_sha256": file_sha(detail), "before": meta["remaining"], "after": post,
                           "counts": report["counts"]}
    fixture, simulation = fixture_case(out)
    detail = out / "fixture.json"
    detail.write_text(json.dumps(fixture, indent=2) + "\n")
    receipt = {"status": "passed", "cases": results, "fixture": fixture["counts"], "simulation": simulation,
               "fixture_detail_sha256": file_sha(detail)}
    (out / "summary.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog-summary", "core", "alu", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.catalog_summary, {"core": args.core, "alu": args.alu})


if __name__ == "__main__":
    main()
