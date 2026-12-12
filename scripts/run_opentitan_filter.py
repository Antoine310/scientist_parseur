"""Reconcile sampled ports of the pinned synchronous OpenTitan filter."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from scripts.oracle_opentitan_filter import PINS, REVISION, SOURCE, WINDOWS, negative_control, vectors, verify
from scripts.rtl_fixtures import blob_sha, git

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/opentitan_filter_probe.sv"


def verify_checkout(root):
    if git(root, "rev-parse", "HEAD") != REVISION or git(root, "rev-parse", "--show-toplevel") != str(root):
        raise ValueError("Wrong pinned OpenTitan filter checkout")
    for path, digest in PINS.items():
        local = root / path
        if local.resolve() != local or blob_sha(local) != digest or git(root, "rev-parse", f"HEAD:{path}") != digest:
            raise ValueError(f"OpenTitan filter blob mismatch: {path}")


def run(root, out):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new report directory outside the official checkout")
    verify_checkout(root)
    version = subprocess.check_output(["verilator", "--version"], text=True, timeout=10).strip()
    if not version.startswith("Verilator 5.040 "):
        raise ValueError(f"Unexpected Verilator version: {version}")
    out.mkdir(parents=True)
    profiles = {}
    for window in WINDOWS:
        name = f"cycles-{window}"
        inputs = vectors(window)
        drive = out / f"{name}.vectors"
        drive.write_text("".join(f"{r} {e} {v}\n" for r, e, v in inputs))
        with TemporaryDirectory(prefix="filter-build-", dir=out) as build:
            with (out / f"{name}.build.log").open("wb") as stream:
                subprocess.run([
                    "verilator", "--binary", "--timing", "-Wno-fatal", "-j", "2", "--Mdir", build,
                    "-o", "probe", "--top-module", "opentitan_filter_probe", f"-GCycles={window}",
                    str(root / SOURCE), str(FIXTURE),
                ], stdout=stream, stderr=subprocess.STDOUT, timeout=150, check=True)
            result = subprocess.run([str(Path(build) / "probe"), f"+vectors={drive}"],
                                    capture_output=True, timeout=20)
        (out / f"{name}.log").write_bytes(result.stdout)
        (out / f"{name}.stderr.log").write_bytes(result.stderr)
        result.check_returncode()
        log = result.stdout.decode()
        profiles[name] = {**verify(log, inputs, window), "cycles": window,
                          "trace_sha256": sha256(result.stdout).hexdigest(),
                          "vectors_sha256": sha256(drive.read_bytes()).hexdigest(),
                          "negative_control": negative_control(log, inputs, window)}
    verify_checkout(root)
    report = {"scope": "binary_synchronous_filter_port_observations", "revision": REVISION,
              "pins": PINS, "fixture_sha256": sha256(FIXTURE.read_bytes()).hexdigest(),
              "verilator": version, "profiles": profiles}
    (out / "filter-simulation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.source_root.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
