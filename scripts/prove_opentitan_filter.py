"""Prove synchronous port equivalence for the pinned OpenTitan filter."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from scripts.oracle_opentitan_filter import PINS, REVISION, SOURCE, WINDOWS
from scripts.run_opentitan_filter import verify_checkout

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/opentitan_filter_formal.sv"
DEPTH = 8


def run(root, out):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new report directory outside the official checkout")
    verify_checkout(root)
    out.mkdir(parents=True)
    inputs = out / "inputs"
    inputs.mkdir()
    source = Path(SOURCE).name
    shutil.copyfile(root / SOURCE, inputs / source)
    shutil.copyfile(FIXTURE, inputs / FIXTURE.name)
    profiles = [(f"{mode}-cycles-{window}", mode, window, 0)
                for window in WINDOWS for mode in ("prove", "cover")]
    profiles.append(("mutated-reference", "bmc", 3, 1))
    results = {}
    for label, mode, window, mutation in profiles:
        spec = out / f"{label}.sby"
        spec.write_text(f"""[options]
mode {mode}
depth {DEPTH}

[engines]
smtbmc bitwuzla

[script]
plugin -i slang
read_slang -DSYNTHESIS --top opentitan_filter_formal -G Cycles={window} -G Mutate={mutation} {source} {FIXTURE.name}
prep -top opentitan_filter_formal

[files]
inputs/{source}
inputs/{FIXTURE.name}
""")
        work = out / label
        with (out / f"{label}.log").open("wb") as stream:
            proc = subprocess.run(["sby", "-d", str(work), spec.name], cwd=out, stdout=stream,
                                  stderr=subprocess.STDOUT, timeout=150)
        expected = "FAIL" if mutation else "PASS"
        status_file = work / "status"
        status = status_file.read_text().split()[0] if status_file.is_file() else "missing_status"
        if status != expected or proc.returncode != (2 if mutation else 0):
            raise ValueError(f"{label} returned {status} (code {proc.returncode})")
        log = (work / "logfile.txt").read_text()
        traces = sorted(work.glob("engine_0/trace*.vcd"))
        if mode == "prove":
            if "successful proof by k-induction" not in log:
                raise ValueError(f"{label} does not contain a successful induction")
        elif not traces or ("Reached cover statement" if mode == "cover" else "Assert failed") not in log:
            raise ValueError(f"{label} must preserve its witness trace")
        results[label] = {"mode": mode, "cycles": window, "status": status, "reference_mutated": bool(mutation),
                          "witnesses": [{"path": str(path.relative_to(out)), "sha256": sha256(path.read_bytes()).hexdigest()}
                                        for path in traces]}
    verify_checkout(root)
    report = {
        "scope": "binary_synchronous_filter_port_equivalence", "revision": REVISION,
        "pins": PINS, "fixture_sha256": sha256(FIXTURE.read_bytes()).hexdigest(), "depth": DEPTH,
        "assumption": "reset asserted at the initial clock sample", "solver": "SBY smtbmc Bitwuzla",
        "yosys": subprocess.check_output(["yosys", "-V"], text=True).strip(), "results": results,
    }
    (out / "filter-formal.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.source_root.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
