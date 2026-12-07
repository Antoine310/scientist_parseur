"""Replay the DECODE dispatch projection on pinned ASTs and a binary fixture."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_decode_dispatch import audit_decode_dispatch
from scripts.oracle_writer_decode_pairs_pr191 import projected_dispatch_counts, verify
from scripts.prove_non_selection_encoding_pr162 import execute as prove
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
TOP = "writer_decode_dispatch_pr191"
TB = "writer_decode_dispatch_tb_pr191"


def verify_simulation(log):
    counts = projected_dispatch_counts()
    expected = []
    for i in range(10):
        for j in range(5):
            expected.append((i, j, counts[-2 if i == 9 else i - 1, j - 1]))
    rows = [tuple(map(int, match)) for match in re.findall(r"(?m)^COUNTS (\d+) (\d+) (\d+)$", log)]
    assert rows == expected
    return {"stimuli": 8192, "admissible_valuations": sum(r[2] for r in rows), "arm_counts": rows}


def simulate(run):
    model = run / "model"
    with (run / "build.log").open("w") as stream:
        subprocess.run(["verilator", "--binary", "--timing", "--top-module", TB, "--Mdir", str(model),
                        str(FIXTURES / (TOP + ".sv")), str(FIXTURES / (TB + ".sv"))],
                       stdout=stream, stderr=subprocess.STDOUT, timeout=180, check=True)
    log = run / "simulation.log"
    with log.open("w") as stream:
        subprocess.run([model / ("V" + TB)], stdout=stream, stderr=subprocess.STDOUT, timeout=30, check=True)
    return {**verify_simulation(log.read_text()), "simulation_log_sha256": file_sha(log),
            "verilator": subprocess.check_output(["verilator", "--version"], text=True).strip()}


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
        diagnostic = load(reference)
        assert diagnostic["status"] == "passed"
        core = Path(diagnostic["core_reference_report"]).resolve().parent
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            context, context_digest = sibling_case(reports_root, 178, design, hashes)
            catalogue, catalogue_digest = sibling_case(reports_root, 190, design, hashes)
            ast = read_ast(folder / INPUTS[0])
            result = audit_decode_dispatch(ast, load(folder / "rtl_index.json"), context, catalogue)
            checked = verify(design, ast, context, catalogue, result)
            report = run / f"{design}.writer-decode-dispatch.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": report.name, "detail_sha256": file_sha(report),
                "pr178_detail_sha256": context_digest, "pr190_detail_sha256": catalogue_digest, **checked,
            }
        summary["simulation"] = simulate(run)
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reports-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.formal:
        prove(args.out, fixture=FIXTURES / (TOP + ".sv"), top=TOP)
    else:
        if args.reference is None or args.reports_root is None:
            parser.error("--reference and --reports-root are required for replay")
        execute(args.out, args.reference.resolve(), args.reports_root.resolve())
