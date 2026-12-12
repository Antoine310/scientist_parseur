"""Compare official OpenTitan arbiter outputs to independent port oracles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from scripts.check_opentitan_arbiters import PROFILES, checked_inputs
from scripts.oracle_opentitan_arbiter_sim import WIDTHS, fixed_choices, fixed_vectors, negative_control, verify
from scripts.oracle_opentitan_arbiters import FIXED, PPC, REVISION, RTL

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/opentitan_arbiter_probe.sv"


def simulate(root, out, *, extra=()):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new report directory outside the official checkout")
    _, pins = checked_inputs(root)
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    if not version.startswith("Verilator 5.040 "):
        raise ValueError(f"Unexpected Verilator version: {version}")
    out.mkdir(parents=True)
    profiles = [(f"fixed-n{n}", n, False, fixed_vectors(n), fixed_choices) for n in WIDTHS]
    profiles.extend(extra)
    result = {}
    modules = (*PROFILES[PPC], FIXED)
    sources = [str(root / RTL / f"{mod}.sv") for mod in modules]
    for name, n, ppc, vectors, choices in profiles:
        vector_file = out / f"{name}.vectors"
        vector_file.write_text("".join(" ".join(f"{word:x}" for word in row) + "\n" for row in vectors))
        with TemporaryDirectory(prefix="arbiter-build-", dir=out) as build:
            with (out / f"{name}.build.log").open("wb") as stream:
                subprocess.run([
                    "verilator", "--binary", "--timing", "-Wno-fatal", "-j", "2", "--Mdir", build,
                    "-o", "probe", "--top-module", "opentitan_arbiter_probe", f"-GN={n}", f"-GPpc={int(ppc)}",
                    "+incdir+" + str(root / RTL), *sources, str(FIXTURE),
                ], stdout=stream, stderr=subprocess.STDOUT, timeout=150, check=True)
            trace = subprocess.run([str(Path(build) / "probe"), f"+vectors={vector_file}"],
                                   cwd=out, capture_output=True, timeout=15)
        (out / f"{name}.log").write_bytes(trace.stdout)
        (out / f"{name}.stderr.log").write_bytes(trace.stderr)
        trace.check_returncode()
        raw = trace.stdout.decode()
        result[name] = {**verify(raw, vectors, n, choices), "request_ports": n,
                        "negative_control": negative_control(raw, vectors, n, choices),
                        "trace_sha256": sha256(trace.stdout).hexdigest(),
                        "vectors_sha256": sha256(vector_file.read_bytes()).hexdigest()}
    if checked_inputs(root)[1] != pins:
        raise ValueError("OpenTitan sources changed during simulation")
    report = {"scope": "directed_opentitan_arbiter_port_comparison", "revision": REVISION,
              "pins": pins, "verilator": version, "fixture_sha256": sha256(FIXTURE.read_bytes()).hexdigest(),
              "profiles": result}
    (out / "simulation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ppc", action="store_true", help="add the rotating PPC profiles")
    args = parser.parse_args()
    from scripts.oracle_opentitan_ppc_sim import profiles

    simulate(args.source_root.resolve(), args.out.resolve(), extra=profiles() if args.ppc else ())


if __name__ == "__main__":
    main()
