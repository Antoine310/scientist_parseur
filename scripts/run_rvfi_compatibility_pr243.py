"""Inventory and compile the unmodified upstream RVFI wrapper on pinned Verilator."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, materialize
from scripts.cv32e40p_pr65 import CORE_PINS, MANIFEST, check_manifest
from scripts.oracle_rvfi_compatibility_pr243 import build_status, inventory, lint_warnings
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources

SCOPE = "official_rvfi_wrapper_compile_qualification"
WRAPPER = "bhv/cv32e40p_tb_wrapper.sv"
INTERFACE = "bhv/cv32e40p_rvfi.sv"
EXTRAS = {
    INTERFACE: "0344319bb5550b460f44abbc3c14ef599681b627",
    WRAPPER: "25245407e41502ce30e3698d560ff56592897fc3",
    "bhv/include/cv32e40p_rvfi_pkg.sv": "f4044e6eca92a4c7dce662bf5005fde1ca505b76",
    "bhv/include/cv32e40p_tracer_pkg.sv": "b9ce57df4367689061c2492f2a9d307d28a5ea64",
    "bhv/insn_trace.sv": "8cdc06d9ebb3b57396d0c91ed3a2965efbd96891",
    "bhv/pipe_freeze_trace.sv": "39a16fa62fafa69684662a8c0172c907529a11f5",
    "rtl/cv32e40p_top.sv": "43eee77bde2d42ea7e4401ae5ee1bb53137a0788",
}


def invoke(work, name, command, timeout):
    log = work / (name + ".log")
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=work, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    return result.returncode, log.read_text()


def execute(out):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    if "official_sources" in out.parts or out.is_relative_to(upstream) or upstream.is_relative_to(out):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": SCOPE, "upstream_commit": COMMIT, "extra_git_blobs": EXTRAS,
               "trace_status": "not_executed"}
    try:
        run(ROOT, install=True, entries=[entry])
        official = work / "official_sources"
        materialize(upstream, official, entry, additional_pins={**CORE_PINS, **EXTRAS})
        order = check_manifest((official / MANIFEST).read_text())
        summary["inventory"] = inventory((official / INTERFACE).read_text(), (official / WRAPPER).read_text())
        version = subprocess.check_output(["verilator", "--version"], text=True).strip()
        assert version.startswith("Verilator 5.040 ")
        summary["verilator"] = version
        summary["cxx"] = subprocess.check_output(["g++", "--version"], text=True).splitlines()[0]
        command = ["--timing", "-Wno-fatal", "--top-module", "cv32e40p_tb_wrapper", "+define+CV32E40P_RVFI",
                   f"-I{official}/rtl/include", f"-I{official}/bhv", f"-I{official}/bhv/include",
                   *[str(official / p) for p in (*order, "rtl/cv32e40p_top.sv", "bhv/include/cv32e40p_tracer_pkg.sv", WRAPPER)]]
        code, lint = invoke(work, "lint", ["verilator", "--lint-only", *command], 60)
        assert code == 0
        summary["missing_pin_warnings"] = lint_warnings(lint, summary["inventory"])
        code, build = invoke(work, "build", ["verilator", "--binary", "-j", "2", *command], 180)
        summary["build_returncode"] = code
        summary["build_status"] = build_status(build, code)
        summary["logs"] = {name: file_sha(work / name) for name in ("lint.log", "build.log")}
        sources(official, {**CORE_PINS, **EXTRAS})
        verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        path = work / "summary.json"
        path.write_text(json.dumps(summary, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    execute(parser.parse_args().out.resolve())
