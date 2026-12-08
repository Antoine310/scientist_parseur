"""Replay each unique pipeline and branch image with the source-pinned ISA engine."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.oracle_external_isa_pr228 import CAMPAIGNS, SCOPE, images, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import ROOT
from scripts.run_external_isa_pr214 import COMMIT, FIXTURE, SOURCES, pinned_sources
from scripts.run_non_selection_literals_pr157 import load


def build_reference(run):
    compiler = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0]
    with (run / "build.log").open("w") as stream:
        subprocess.run(["cc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-iquote", str(run), str(FIXTURE),
                        "-o", str(run / "reference")], stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=30)
    return {"compiler": compiler, "build_log_sha256": file_sha(run / "build.log")}


def execute(out, reports_root, source_root):
    if "official_sources" in out.parts or any(out.is_relative_to((ROOT / entry["destination"]).resolve())
                                              for entry in load_lock()):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": SCOPE, "external_commit": COMMIT, "external_source_sha256": SOURCES,
               "adapter_sha256": file_sha(FIXTURE), "retirement_trace": "not_observed_in_rtl",
               "formal_proof": "not_performed", "parents": {}, "cases": {}}
    try:
        pinned_sources(run, source_root)
        summary.update(build_reference(run))
        reports, directories = {}, {}
        for n in CAMPAIGNS:
            path, = (reports_root / f"pr{n}").glob("run-*/summary.json")
            summary["parents"][str(n)] = file_sha(path)
            reports[n], directories[n] = load(path), path.parent
        groups = images(reports, lambda n, name: (directories[n] / name).read_bytes())
        for digest, group in sorted(groups.items()):
            program = run / f"{digest}.hex"
            program.write_bytes(group["image"])
            trace = run / f"{digest}.log"
            with trace.open("w") as stream:
                subprocess.run([run / "reference", program], stdout=stream, stderr=subprocess.STDOUT,
                               check=True, timeout=10)
            summary["cases"][digest] = {"trace": trace.name, "trace_sha256": file_sha(trace),
                                         **verify(trace.read_text(), group)}
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    parser.add_argument("--external-source", type=Path)
    args = parser.parse_args()
    execute(args.out.resolve(), args.reports_root.resolve(), args.external_source)
