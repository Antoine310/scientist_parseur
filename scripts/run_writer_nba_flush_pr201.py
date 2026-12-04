"""Reconcile unforced FLUSH_WB trajectories, exact pre-edge reads and the NBA."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.writer_local_last import evaluate_local_last
from rtlprep.writer_nba_correspondence import correlate
from scripts.oracle_writer_inventory_pr195 import TARGET
from scripts.oracle_writer_nba_flush_pr201 import EXPECTED, controls, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_fill_pr160 import sibling_case
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_writer_case_guards_pr182 import ROOT, simulate


def observe(log):
    prefix = TARGET.rsplit(".", 1)[0] + "."
    samples, active, edges = [], None, []
    for line in log.splitlines():
        if line.startswith("FLUSH_NBA_BEGIN "):
            assert active is None
            active = int(line.split()[1])
            assert active == len(samples) and active < len(EXPECTED)
        elif line.startswith("FSM_EDGE "):
            assert active is not None
            edge = list(map(int, line.split()[1:]))
            assert len(edge) == 4
            edges.append(edge)
        elif line.startswith("FLUSH_NBA "):
            i, reset, q, d, next_q, labels, mask = map(int, line.split()[1:])
            assert active == i and 0 <= labels < 256 and 0 <= mask < 64
            samples.append({"sample": i, "probe": EXPECTED[i][0], "reset_n": reset, "pre_q": q,
                            "pre_d": d, "post_q": next_q, "labels": labels, "control_mask": mask,
                            "ingress": edges, "readings": {prefix + k: v for k, v in controls(labels, mask).items()}})
            active, edges = None, []
    assert active is None and len(samples) == len(EXPECTED)
    return {"samples": samples}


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
        summary["simulation"] = simulate(run, core / "official_sources", arguments=("+flush_nba_probe",),
                                         verify_log=observe)
        for design, folder in (("alu", reference.parent / "alu"), ("core", core / "static")):
            hashes = {key: file_sha(folder / key) for key in INPUTS}
            parents = {n: sibling_case(reports_root, n, design, hashes) for n in (178, 194, 195, 197, 200)}
            context, pairs, inventory, register, matrix = [value for value, _ in parents.values()]
            if design == "core":
                ast = read_ast(folder / INPUTS[0])
                probes = [(name, controls(labels, mask)) for name, labels, mask, *_ in EXPECTED]
                model = evaluate_local_last(ast, load(folder / "rtl_index.json"), context, inventory,
                                            pairs, TARGET, 9, probes, {})
                assert {k: v for k, v in model.items() if k != "items"} == {
                    k: v for k, v in matrix.items() if k != "matrix"}
                samples = summary["simulation"]["samples"]
                result = correlate(model, register, samples)
                stats = verify(ast, samples, result, matrix)
            else:
                assert not context["targets"] and pairs["items"] == inventory["items"] == register["items"] == []
                assert matrix["matrix"]["modeled"] == 0
                result = {"scope": "exact_direct_writer_to_local_nba_observation", "items": []}
                stats = {"matched": 0, "last_writers": []}
            path = run / f"{design}.flush-nba.json"
            path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["cases"][design] = {
                "input_sha256": hashes, "detail_file": path.name, "detail_sha256": file_sha(path),
                **{f"pr{n}_detail_sha256": digest for n, (_, digest) in parents.items()}, **stats,
            }
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "reference", "reports-root"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    execute(args.out, args.reference.resolve(), args.reports_root.resolve())
