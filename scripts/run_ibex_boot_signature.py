"""Run shared directed RV32I programs on the official Ibex core and FF register file."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from rtlprep.manifest import load_design
from rtlprep.runner import common_verilator_args
from scripts.check_ibex_core_inventory import inventory, pinned_blob
from scripts.check_ibex_native_core import design_inputs
from scripts.oracle_core_boot_pr203 import PROGRAMS
from scripts.oracle_cva6_boot_signature import image
from scripts.oracle_ibex_boot_signature import check_mutated_store, verify

REGISTER_FILE = "rtl/ibex_register_file_ff.sv"
BENCH = Path(__file__).resolve().parents[1] / "tests/fixtures/ibex_boot_signature.sv"
BASELINE = "Verilator 5.040"
FLAGS = ("--binary", "--timing", "-Wno-fatal", "-j", "2")


def run(root, out, *, extra_profiles=None):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new output directory outside the official Ibex checkout")
    direct = inventory(root)
    manifest, inputs = design_inputs(root, direct)
    rf_blob = pinned_blob(root, REGISTER_FILE)
    manifest["sources"].append(str(root / REGISTER_FILE))
    out.mkdir(parents=True)
    path = out / "design.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    if not version.startswith(BASELINE + " "):
        raise ValueError(f"Expected {BASELINE}, got {version}")

    build = out / "build"
    build_log = out / "build.log"
    with build_log.open("wb") as stream:
        subprocess.run(["verilator", *FLAGS, "--Mdir", str(build), "-o", "ibex_boot",
                        "--top-module", "ibex_boot_signature",
                        *common_verilator_args(load_design(path))[2:], str(BENCH)],
                       stdout=stream, stderr=subprocess.STDOUT, timeout=180, check=True)

    profiles = {name: (words, (), verify) for name, words in PROGRAMS.items()}
    for name, profile in (extra_profiles or {}).items():
        if name in profiles:
            raise ValueError(f"Duplicate Ibex profile: {name}")
        profiles[name] = profile
    cases = {}
    for name, (words, arguments, verifier) in profiles.items():
        program = out / f"{name}.hex"
        program.write_bytes(image(words))
        trace = subprocess.run([str(build / "ibex_boot"), f"+image={program}", *arguments],
                               cwd=out, capture_output=True, timeout=30)
        (out / f"{name}.log").write_bytes(trace.stdout)
        (out / f"{name}.stderr.log").write_bytes(trace.stderr)
        trace.check_returncode()
        log = trace.stdout.decode()
        cases[name] = {
            "program_sha256": sha256(program.read_bytes()).hexdigest(),
            "trace_sha256": sha256(trace.stdout).hexdigest(),
            **verifier(log, words),
            "negative_control": check_mutated_store(log, words, verifier),
        }
    if design_inputs(root, inventory(root))[1] != inputs or pinned_blob(root, REGISTER_FILE) != rf_blob:
        raise ValueError("Official Ibex source changed during the experiment")
    result = {
        "scope": "directed_ibex_core_and_external_ff_register_file_signatures",
        "revision": direct["revision"], "register_file_blob": rf_blob,
        "verilator": version, "flags": list(FLAGS), "fixture_sha256": sha256(BENCH.read_bytes()).hexdigest(),
        "build_log_sha256": sha256(build_log.read_bytes()).hexdigest(),
        "warning_tags": sorted(set(re.findall(r"^%Warning-([^:]+):", build_log.read_text(), re.M))),
        "cases": cases,
    }
    (out / "boot.result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--data-delay", action="store_true", help="replay #204 with two directed load delays")
    args = parser.parse_args()
    from scripts.oracle_ibex_data_delay import profiles

    print(json.dumps(run(args.source_root.resolve(), args.out.resolve(),
                         extra_profiles=profiles() if args.data_delay else None), indent=2))


if __name__ == "__main__":
    main()
