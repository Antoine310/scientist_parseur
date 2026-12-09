"""Run a bounded shared ISA signature on the official RV64 CVA6 top."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from rtlprep.filelist import write_manifest
from rtlprep.manifest import load_design
from rtlprep.runner import common_verilator_args
from scripts.check_cva6_core_elaboration import CONFIG64
from scripts.check_cva6_core_filelist import ENTRY, HPD, PINS, compare, expected_inventory
from scripts.oracle_core_boot_pr203 import PROGRAMS
from scripts.oracle_cva6_boot_signature import image, verify, check_mutated_write

BENCH = Path(__file__).resolve().parents[1] / "tests/fixtures/cva6_boot_signature.sv"
BASELINE = "Verilator 5.040"
FLAGS = ("--binary", "--timing", "-Wno-fatal", "-j", "2", "--output-split", "15000",
         "--output-split-cfuncs", "500")


def run(source, out, *, extra_profiles=None):
    if out.exists() or out.is_relative_to(source):
        raise ValueError("Use a new output directory outside the official RTL checkout")
    inventory = expected_inventory(source, CONFIG64)
    manifest = out / "design.json"
    write_manifest(source / ENTRY, root=source, top="cva6", output=manifest,
                   path_vars={"CVA6_REPO_DIR": str(source), "HPDCACHE_DIR": str(source / HPD), "TARGET_CFG": CONFIG64})
    compare(manifest, source, inventory)
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    if not version.startswith(BASELINE + " "):
        raise ValueError(f"Expected {BASELINE}, got {version}")

    build_log = out / "build.log"
    build = out / "build"
    with build_log.open("wb") as stream:
        subprocess.run(["verilator", *FLAGS, "--Mdir", str(build), "-o", "core_boot",
                        "--top-module", "cva6_boot_signature",
                        *common_verilator_args(load_design(manifest))[2:], str(BENCH)],
                       stdout=stream, stderr=subprocess.STDOUT, timeout=420, check=True)
    cases = {}
    profiles = {name: (words, (), verify) for name, words in PROGRAMS.items()}
    for name, profile in (extra_profiles or {}).items():
        if name in profiles:
            raise ValueError(f"Duplicate architectural profile: {name}")
        profiles[name] = profile
    for scenario, (words, arguments, verifier) in profiles.items():
        program = out / f"{scenario}.hex"
        program.write_bytes(image(words))
        working = out / "simulation" / scenario
        working.mkdir(parents=True)
        trace = subprocess.run([str(build / "core_boot"), f"+image={program}", *arguments],
                               cwd=working, capture_output=True, timeout=30)
        (out / f"{scenario}.log").write_bytes(trace.stdout)
        (out / f"{scenario}.stderr.log").write_bytes(trace.stderr)
        trace.check_returncode()
        cases[scenario] = {
            "program_sha256": sha256(program.read_bytes()).hexdigest(),
            "trace_sha256": sha256(trace.stdout).hexdigest(),
            **verifier(trace.stdout.decode(), words),
            "negative_control": check_mutated_write(trace.stdout.decode(), words, verifier),
        }
    if expected_inventory(source, CONFIG64) != inventory:
        raise ValueError("Official source changed during the experiment")
    result = {
        "scope": "directed_architectural_store_signature_not_retirement",
        "configuration": CONFIG64, "commits": PINS, "verilator": version, "flags": list(FLAGS),
        "fixture_sha256": sha256(BENCH.read_bytes()).hexdigest(),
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
    parser.add_argument("--axi-memory", action="store_true", help="replay the pinned #204 data-latency profiles")
    parser.add_argument("--axi-guarded-store", action="store_true", help="replay the pinned #227 branch profiles")
    parser.add_argument("--axi-fetch-gap", action="store_true", help="replay #203 with gaps between ROM beats")
    args = parser.parse_args()
    extra_profiles = {}
    if args.axi_memory:
        from scripts.oracle_cva6_axi_memory import profiles

        extra_profiles.update(profiles())
    if args.axi_guarded_store:
        from scripts.oracle_cva6_axi_guarded_store import profiles

        extra_profiles.update(profiles())
    if args.axi_fetch_gap:
        from scripts.oracle_cva6_axi_fetch_gap import profiles

        extra_profiles.update(profiles())
    print(json.dumps(run(args.source_root.resolve(), args.out.resolve(),
                         extra_profiles=extra_profiles), indent=2))


if __name__ == "__main__":
    main()
