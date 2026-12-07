"""Run a source-pinned independent RV32 emulator against whole-core observations."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request

from rtlprep.census_query import file_sha
from scripts.oracle_external_isa_pr214 import reconcile
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import ROOT
from scripts.run_non_selection_literals_pr157 import load

COMMIT = "84858f58cb41899705e2ff2d6ee3b2d5c0795bfe"
UPSTREAM = f"https://raw.githubusercontent.com/cnlohr/mini-rv32ima/{COMMIT}/"
SOURCES = {
    "mini-rv32ima/mini-rv32ima.h": "049b916d9ad628fbe9f67fd3401412c0100b0369efc93acdf81c0c0d51293dc1",
    "LICENSE": "979f7a246f28f5b94c5122d5fb766c1add860c7cefcd04c64ddb5523294208dc",
}
FIXTURE = ROOT / "tests/fixtures/mini_rv32_reference_pr214.c"
CAMPAIGNS = (203, 204, 205, 207, 212)


def pinned_sources(directory, source_root):
    for path, digest in SOURCES.items():
        target = directory / Path(path).name
        if source_root is None:
            with urllib.request.urlopen(UPSTREAM + path, timeout=30) as reply:
                body = reply.read(131073)
            if not body or len(body) > 131072:
                raise ValueError("ISA source size outside bounds")
            target.write_bytes(body)
        else:
            shutil.copyfile(source_root / target.name, target)
        if file_sha(target) != digest:
            raise ValueError(f"ISA source differs from pin: {target.name}")


def execute(out, reports_root, source_root, *, division=False):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": "external_rv32_reference_for_directed_core_images",
               "external_commit": COMMIT, "external_source_sha256": SOURCES,
               "adapter_sha256": file_sha(FIXTURE), "retirement_trace": "not_observed_in_rtl",
               "formal_proof": "not_performed", "parents": {}, "cases": {}}
    try:
        pinned_sources(run, source_root)
        summary["compiler"] = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0]
        with (run / "build.log").open("w") as stream:
            subprocess.run(["cc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-iquote", str(run),
                            str(FIXTURE), "-o", str(run / "reference")], stdout=stream, stderr=subprocess.STDOUT,
                           check=True, timeout=30)
        summary["build_log_sha256"] = file_sha(run / "build.log")
        parents = {}
        campaigns = (215,) if division else CAMPAIGNS
        for n in campaigns:
            path, = (reports_root / f"pr{n}").glob("run-*/summary.json")
            report = load(path)
            assert report["status"] == "passed"
            parents[n] = path.parent, report["cases"]
            summary["parents"][str(n)] = file_sha(path)
        for n in campaigns if division else campaigns[:-1]:
            folder, parent = parents[n]
            names = sorted({case.rsplit("-", 1)[0] for case in parent})
            for name in names:
                tags = [f"{name}-{mode}" for mode in ("direct", "stalled")]
                rtl_cases = [parent[tag] for tag in tags]
                program = folder / rtl_cases[0]["program"]
                digest = file_sha(program)
                assert all(case["program_sha256"] == digest for case in rtl_cases)
                id_cases = [parents[212][1][tag] for tag in tags] if n in (204, 207) else []
                assert all(case["program_sha256"] == digest for case in id_cases)
                words = [int(line, 16) for line in program.read_text().splitlines()]
                trace = run / f"{name}.log"
                with trace.open("w") as stream:
                    subprocess.run([run / "reference", program], stdout=stream, stderr=subprocess.STDOUT,
                                   check=True, timeout=10)
                summary["cases"][name] = {
                    "rtl_stage": n, "program_sha256": digest, "trace": trace.name, "trace_sha256": file_sha(trace),
                    **reconcile(trace.read_text(), words, rtl_cases, id_cases),
                }
        summary["status"] = "passed"
    finally:
        report_path = run / "summary.json"
        report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(report_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "reports-root"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--external-source", type=Path)
    parser.add_argument("--division", action="store_true")
    args = parser.parse_args()
    execute(args.out, args.reports_root, args.external_source, division=args.division)
