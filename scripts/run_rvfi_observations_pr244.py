"""Execute the pinned upstream monitor without C++ function splitting."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, materialize
from scripts.cv32e40p_pr65 import CORE_PINS, MANIFEST, check_manifest
from scripts.oracle_core_illegal_pr240 import PROGRAMS
from scripts.oracle_rvfi_observations_pr244 import SCOPE, bench_source, unbound_reads, verify
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_core_boot_pr203 import FIXTURE, TOP
from scripts.run_non_selection_literals_pr157 import load
from scripts.run_rvfi_compatibility_pr243 import EXTRAS, INTERFACE, WRAPPER, invoke

MONITOR = ROOT / "tests/fixtures/rvfi_observer_pr244.svh"
FLAGS = ["--output-split", "0", "--output-split-cfuncs", "0"]


def execute(out, reports_root):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    if "official_sources" in out.parts or out.is_relative_to(upstream) or upstream.is_relative_to(out):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    result = {"status": "failed", "scope": SCOPE, "upstream_commit": COMMIT, "extra_git_blobs": EXTRAS,
              "retirement_trace": "not_established", "flags": FLAGS, "cases": {}}
    try:
        run(ROOT, install=True, entries=[entry])
        official = work / "official_sources"
        materialize(upstream, official, entry, additional_pins={**CORE_PINS, **EXTRAS})
        order = check_manifest((official / MANIFEST).read_text())
        result["unbound_inputs_referenced_in_body"] = unbound_reads((official / INTERFACE).read_text(),
                                                                   (official / WRAPPER).read_text())
        bench = work / "bench.sv"
        bench.write_text(bench_source(FIXTURE.read_text(), MONITOR.read_text()))
        result.update(fixture_sha256=file_sha(FIXTURE), monitor_sha256=file_sha(MONITOR), bench_sha256=file_sha(bench))
        version = subprocess.check_output(["verilator", "--version"], text=True).strip()
        assert version.startswith("Verilator 5.040 ")
        result["verilator"] = version
        model = work / "model" / f"V{TOP}"
        binary_command = ["verilator", "--binary", "--timing", "-j", "2", "-Wno-fatal", *FLAGS,
                          "--top-module", TOP, "+define+CV32E40P_RVFI", "--Mdir", str(model.parent),
                          f"-I{official}/rtl/include", f"-I{official}/bhv", f"-I{official}/bhv/include",
                          *[str(official / p) for p in (*order, "rtl/cv32e40p_top.sv", "bhv/include/cv32e40p_tracer_pkg.sv", WRAPPER)],
                          str(bench)]
        code, _ = invoke(work, "build", binary_command, 180)
        assert code == 0 and model.is_file(), work / "build.log"
        result["build_log_sha256"] = file_sha(work / "build.log")
        parent, = (reports_root / "pr240").glob("run-*/summary.json")
        isa, = (reports_root / "pr241").glob("run-*/summary.json")
        parent_report, isa_report = load(parent), load(isa)
        assert parent_report["status"] == isa_report["status"] == "passed"
        assert isa_report["parent_sha256"] == file_sha(parent)
        result["parents"] = {"240": file_sha(parent), "241": file_sha(isa)}
        for tag, case in parent_report["cases"].items():
            name, mode = tag.rsplit("-", 1)
            words = PROGRAMS[name]
            program = parent.parent / case["program"]
            assert file_sha(program) == case["program_sha256"] == isa_report["cases"][tag]["program_sha256"]
            command = [model, f"+image={program}", "+data_memory", "+trap_image", "+id_events", "+trace_memory_ex",
                       "+divider_operand", f"+load_response_delay={name.rsplit('_', 1)[-1]}"]
            if mode == "stalled":
                command.append("+stall")
            code, log = invoke(work, tag, command, 20)
            assert code == 0
            evidence = verify(log, name, words, mode == "stalled", isa_report["cases"][tag])
            assert all(case[key] == value for key, value in evidence["verified_rtl"].items())
            result["cases"][tag] = {"trace_sha256": file_sha(work / f"{tag}.log"), **evidence}
        sources(official, {**CORE_PINS, **EXTRAS})
        verify_checkout(upstream, entry)
        result["status"] = "passed"
    finally:
        path = work / "summary.json"
        path.write_text(json.dumps(result, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reports-root", type=Path, required=True)
    args = parser.parse_args()
    execute(args.out.resolve(), args.reports_root.resolve())
