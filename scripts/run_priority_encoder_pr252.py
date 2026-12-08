"""Check the exact verilog-axis encoder by proof and exhaustive simulation."""
import argparse
import json
from pathlib import Path
import subprocess

from rtlprep.census_query import file_sha
from scripts.oracle_priority_encoder_pr252 import WIDTHS, NEGATIVE, audit_counterexample, audit_vectors
from scripts.rtl_fixtures import load_lock, verify_checkout
from scripts.run_reset_formal_pr48 import FIXTURES, config, task

ENTRY = next(row for row in load_lock() if row["repository"] == "alexforencich/verilog-axis")
RTL = "rtl/priority_encoder.v"
FIXTURE = FIXTURES / "priority_encoder_pr252.sv"
TOP = "priority_encoder_pr252_formal"


def interpret(read, hashes):
    data = json.loads(read("summary.json"))
    assert data["revision"] == ENTRY["commit"] and data["git_blob"] == ENTRY["blobs"][RTL]
    executions = data["formal"]
    assert executions.keys() == {"prove", "bmc"}
    for mode, top, status, code in (("prove", TOP, "PASS", 0), ("bmc", NEGATIVE, "FAIL", 2)):
        record = executions[mode]
        assert (record["mode"], record["sby_status"], record["returncode"]) == (mode, status, code)
        assert record["source_sha256"] == hashes
        assert read(f"{mode}/task.sby").decode() == config(mode, list(hashes), top, depth=2, engine="bitwuzla")
        assert read(f"{mode}/work/status").decode().split()[0] == status
        assert f"DONE ({status}, rc={code})" in read(f"{mode}/console.log").decode()
    assert not executions["prove"]["traces"]
    path, = executions["bmc"]["traces"]
    facts = audit_counterexample(read(f"bmc/{path}").decode())
    assert facts == data["reversed_oracle_counterexample"]
    expected = {}
    for width in WIDTHS:
        for mode in (0, 1):
            label = f"w{width}-lsb{mode}"
            expected[label] = audit_vectors(read(f"{label}.log").decode(), width, bool(mode))
    assert data["simulation"] == expected
    return data


def execute(root, out):
    if not __debug__:
        raise RuntimeError("Enable oracle assertions")
    root, out = root.resolve(), out.resolve()
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new output directory outside the source checkout")
    verify_checkout(root, ENTRY)
    sources = [root / RTL, FIXTURE]
    hashes = {p.name: file_sha(p) for p in sources}
    results = {
        mode: task(out / mode, sources, top, mode, depth=2, engine="bitwuzla")
        for mode, top in (("prove", TOP), ("bmc", NEGATIVE))
    }
    negative, = results["bmc"]["traces"]
    proof = results["prove"]
    if proof["status"] != "passed" or results["bmc"]["status"] != "expected_counterexample":
        raise RuntimeError("Unexpected SBY verdict")
    simulation = {}
    for width in WIDTHS:
        for mode in (0, 1):
            label = f"w{width}-lsb{mode}"
            image = out / (label + ".vvp")
            top = "priority_encoder_pr252_sim"
            subprocess.run(
                ["iverilog", "-g2012", "-s", top, f"-P{top}.WIDTH={width}",
                 f"-P{top}.LSB_FIRST={mode}", "-o", image, *sources], check=True, timeout=30,
            )
            log = subprocess.check_output(["vvp", image], text=True, timeout=30)
            (out / f"{label}.log").write_text(log)
            simulation[label] = audit_vectors(log, width, bool(mode))
    summary = {
        "revision": ENTRY["commit"], "git_blob": ENTRY["blobs"][RTL],
        "scope": "two-state valid-input priority at widths 2, 3, 5 and 8, both directions",
        "invalid_input_payload": "outside_contract",
        "formal": results,
        "reversed_oracle_counterexample": audit_counterexample((out / "bmc" / negative).read_text()),
        "simulation": simulation,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    verify_checkout(root, ENTRY)
    return interpret(lambda name: (out / name).read_bytes(), hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(execute(args.source_root, args.out), indent=2))


if __name__ == "__main__":
    main()
