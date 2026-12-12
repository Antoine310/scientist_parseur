"""Check modeled writer identity and isolated events on the pinned controller."""
import argparse
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_omissions import at
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.register_event_correspondence import reconcile
from scripts.oracle_writer_inventory_pr195 import TARGET
from scripts.oracle_writer_nba_pr198 import READS
from scripts.rtl_fixtures import load_lock
from scripts.run_integral_conversion_chains import ROOT, load
from scripts.run_writer_case_guards_pr182 import simulate

CASES = (
    ("ecall", 583, 8),
    ("ecall_step", 681, 8),
    ("fence", 589, 8),
    ("fence_step", 701, 13),
)
EVENTS = (
    ("sample", (0, 1), (1, 1)),
    ("hold", (1, 1), (0, 1)),
    ("reset", (0, 1), (0, 0)),
    ("hold", (0, 0), (0, 1)),
)
RECORD = re.compile(r"WRITER_EVENT" + r" (\d+)" * 10 + r" ([01]{26})")


def observe(log):
    samples = []
    prefix = TARGET.rsplit(".", 1)[0] + "."
    for line in log.splitlines():
        if not line.startswith("WRITER_EVENT "):
            continue
        match = RECORD.fullmatch(line)
        assert match is not None, line
        trial, phase, clk, rst, q, d, next_clk, next_rst, next_q, next_d = map(int, match.groups()[:-1])
        assert (trial, phase) == divmod(len(samples), len(EVENTS)) and trial < len(CASES)
        samples.append({"sample": len(samples), "probe": CASES[trial][0],
                        "before": {"clk": clk, "reset_n": rst, "q": q, "d": d},
                        "after": {"clk": next_clk, "reset_n": next_rst, "q": next_q, "d": next_d},
                        "readings": {prefix + k: int(v) for k, v in zip(READS, match[11], strict=True)}})
    assert len(samples) == len(CASES) * len(EVENTS)
    return {"samples": samples}


def verify(ast, observed, report):
    for i, (sample, result) in enumerate(zip(observed, report["items"], strict=True)):
        trial, phase = divmod(i, len(EVENTS))
        probe, line, q = CASES[trial]
        event, pre_flags, post_flags = EVENTS[phase]
        high = {"instr_valid_i", "id_ready_i", "ecall_insn_i" if trial < 2 else "fencei_insn_i"}
        if trial % 2:
            high.add("debug_single_step_i")
        before, after = sample["before"], sample["after"]
        assert (before["clk"], before["reset_n"]) == pre_flags
        assert (after["clk"], after["reset_n"]) == post_flags
        assert (before["q"], after["q"]) == ((5, q), (q, q), (q, 0), (0, 0))[phase]
        assert result["sample"] == i and result["probe"] == probe and result["event"] == event
        assert result["status"] == "matched_value" and result["post_q"] == after["q"]
        if event == "sample":
            writer = result["writer_model"]
            assert before["d"] == q and writer["status"] == "matched"
            assert {k.rsplit(".", 1)[-1] for k, v in sample["readings"].items() if v} == high
            assert writer["matched_readings"] == 26
            assert at(ast, writer["modeled_final_writer_ast_path"])["source_line_start"] == line
            assert at(ast, writer["sample_nba_ast_path"])["source_line_start"] == 1449
        else:
            assert "writer_model" not in result
            if event == "reset":
                assert at(ast, result["reset_assignment_ast_path"])["source_line_start"] == 1437


def bound_case(summary_path, hashes):
    summary = load(summary_path)
    assert summary["status"] == "passed"
    case = summary["cases"]["core"]
    assert case["input_sha256"] == hashes
    path = summary_path.parent / case["detail_file"]
    assert file_sha(path) == case["detail_sha256"]
    return load(path), case["detail_sha256"]


def run(out, core, official, last, register):
    out = out.resolve()
    if out.is_relative_to(official.resolve()) or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("use a new report directory outside the official RTL checkouts")
    out.mkdir(parents=True)
    hashes = {key: file_sha(core / key) for key in INPUTS}
    writer_model, last_hash = bound_case(last, hashes)
    register_model, register_hash = bound_case(register, hashes)
    with TemporaryDirectory(prefix="decode-events-", dir=out) as build:
        probe = Path(build)
        simulation = simulate(probe, official, arguments=("+writer_equal_cycle_probe",), verify_log=observe)
        shutil.copyfile(probe / "simulation.log", out / "simulation.log")
        shutil.copyfile(probe / "build.log", out / "build.log")
    samples = simulation["samples"]
    result = reconcile(writer_model, register_model, samples)
    verify(read_ast(core / INPUTS[0]), samples, result)
    assert hashes == {key: file_sha(core / key) for key in INPUTS}
    data = {"status": "passed", "input_sha256": hashes, "writer_model_sha256": last_hash,
            "register_model_sha256": register_hash, "simulation": simulation, "result": result}
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("core", "official", "last", "register", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.core, args.official, args.last, args.register)


if __name__ == "__main__":
    main()
