"""Reconcile memory provenance #229 with the pinned ISA logs produced by #228."""
import argparse
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import file_sha
from scripts.oracle_memory_isa_pr230 import SCOPE, verify
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import ROOT
from scripts.run_non_selection_literals_pr157 import load


def execute(out, reports_root):
    if "official_sources" in out.parts or any(out.is_relative_to((ROOT / entry["destination"]).resolve())
                                              for entry in load_lock()):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    result = {"status": "failed", "scope": SCOPE, "retirement_trace": "not_observed_in_rtl",
              "formal_proof": "not_performed", "parents": {}, "cases": {}}
    try:
        isa_path, = (reports_root / "pr228").glob("run-*/summary.json")
        rtl_path, = (reports_root / "pr229").glob("run-*/summary.json")
        isa, rtl = load(isa_path), load(rtl_path)
        assert isa["status"] == rtl["status"] == "passed"
        result["parents"] = {"228": file_sha(isa_path), "229": file_sha(rtl_path)}
        for tag, case in rtl["cases"].items():
            digest = case["program_sha256"]
            ref = isa["cases"][digest]
            parent = 227 if tag.startswith("branch_store_") else 226
            assert [parent, tag] in ref["rtl_references"]
            program = rtl_path.parent / case["program"]
            trace = isa_path.parent / ref["trace"]
            assert file_sha(program) == digest and file_sha(trace) == ref["trace_sha256"]
            words = [int(line, 16) for line in program.read_text().splitlines()]
            effects = verify(trace.read_text(), words, case["memory_records"])
            result["cases"][tag] = {"program_sha256": digest, "trace_sha256": ref["trace_sha256"], "effects": effects}
        result["status"] = "passed"
    finally:
        output = run / "summary.json"
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out.resolve(), args.reports_root.resolve())
