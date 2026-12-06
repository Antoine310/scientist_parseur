"""Run the source-pinned ISA engine for the reserved-branch and NOP images."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.oracle_illegal_isa_pr241 import SCOPE, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import ROOT
from scripts.run_external_isa_pr214 import COMMIT, FIXTURE, SOURCES, pinned_sources
from scripts.run_external_isa_pr228 import build_reference
from scripts.run_non_selection_literals_pr157 import load


def execute(out, reports_root, source_root):
    if "official_sources" in out.parts or any(out.is_relative_to((ROOT / entry["destination"]).resolve())
                                              for entry in load_lock()):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    result = {"status": "failed", "scope": SCOPE, "external_commit": COMMIT, "external_source_sha256": SOURCES,
              "adapter_sha256": file_sha(FIXTURE), "retirement_trace": "not_observed_in_rtl",
              "formal_proof": "not_performed", "cases": {}}
    try:
        pinned_sources(run, source_root)
        result.update(build_reference(run))
        path, = (reports_root / "pr240").glob("run-*/summary.json")
        parent = load(path)
        assert parent["status"] == "passed" and parent["retirement_trace"] == "not_observed"
        result["parent_sha256"] = file_sha(path)
        for name, case in sorted(parent["cases"].items()):
            digest = case["program_sha256"]
            program = path.parent / case["program"]
            assert file_sha(program) == digest
            trace = run / f"{digest}.log"
            if not trace.exists():
                with trace.open("w") as stream:
                    subprocess.run([run / "reference", program], stdout=stream, stderr=subprocess.STDOUT,
                                   check=True, timeout=10)
            words = [int(line, 16) for line in program.read_text().splitlines()]
            result["cases"][name] = {"program_sha256": digest, "trace": trace.name, "trace_sha256": file_sha(trace),
                                     **verify(trace.read_text(), words, case)}
        result["status"] = "passed"
    finally:
        output = run / "summary.json"
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    parser.add_argument("--external-source", type=Path)
    args = parser.parse_args()
    execute(args.out.resolve(), args.reports_root.resolve(), args.external_source)
