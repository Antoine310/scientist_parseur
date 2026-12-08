"""Simulate pinned wbuart32 RX against independent directed wire scenarios."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from rtlprep.census_query import file_sha
from scripts.oracle_rxuart_pr253 import BAUDS, audit, plan
from scripts.rtl_fixtures import load_lock, verify_checkout
from scripts.run_reset_formal_pr48 import FIXTURES

ENTRY = next(row for row in load_lock() if row["repository"] == "ZipCPU/wbuart32")
RTL = "rtl/rxuart.v"
FIXTURE = FIXTURES / "rxuart_pr253.sv"
TOP = "rxuart_pr253"


def stimulus(baud):
    return "".join(f"{reset}{level}\n" for reset, level in plan(baud)[0]).encode()


def interpret(read, hashes):
    report = json.loads(read("summary.json"))
    assert report["revision"] == ENTRY["commit"] and report["git_blob"] == ENTRY["blobs"][RTL]
    assert report["source_sha256"] == hashes
    assert report["profiles"].keys() == {str(b) for b in BAUDS}
    for baud in BAUDS:
        raw = read(f"baud-{baud}/samples.log")
        assert report["profiles"][str(baud)] == {
            "transcript_sha256": sha256(raw).hexdigest(),
            "stimulus_sha256": sha256(stimulus(baud)).hexdigest(),
            **audit(raw.decode(), baud),
        }
        assert read(f"baud-{baud}/stimulus.txt") == stimulus(baud)
    return report


def execute(root, out):
    if not __debug__:
        raise RuntimeError("Enable oracle assertions")
    root, out = root.resolve(), out.resolve()
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new output directory outside the source checkout")
    verify_checkout(root, ENTRY)
    sources = [root / RTL, FIXTURE]
    hashes = {p.name: file_sha(p) for p in sources}
    profiles = {}
    for baud in BAUDS:
        directory = out / f"baud-{baud}"
        directory.mkdir(parents=True)
        wire = stimulus(baud)
        (directory / "stimulus.txt").write_bytes(wire)
        subprocess.run(["iverilog", "-g2012", "-s", TOP, f"-P{TOP}.BAUD={baud}",
                        f"-P{TOP}.CYCLES={len(wire.splitlines())}", "-o", "rx.vvp", *sources],
                       cwd=directory, check=True, timeout=30)
        raw = subprocess.check_output(["vvp", "rx.vvp"], cwd=directory, timeout=30)
        (directory / "samples.log").write_bytes(raw)
        profiles[str(baud)] = {
            "transcript_sha256": sha256(raw).hexdigest(),
            "stimulus_sha256": sha256(wire).hexdigest(), **audit(raw.decode(), baud),
        }
    summary = {
        "revision": ENTRY["commit"], "git_blob": ENTRY["blobs"][RTL], "source_sha256": hashes,
        "scope": "directed_8n1_simulation_at_16_and_31_cycles_per_bit",
        "profiles": profiles,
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
