"""Compare the bounded native hierarchy on two pinned CPU cores."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from rtlprep.analysis_budgets import read_ast
from scripts.check_cva6_core_elaboration import CLOCKS, CONFIG64
from scripts.check_cva6_core_filelist import CONFIG, ENTRY, HPD, compare, expected_inventory
from scripts.cv32e40p_pr63 import COMMIT, blob_bytes
from scripts.cv32e40p_pr65 import CORE_PINS, MANIFEST, TOP, check_manifest
from scripts.run_cv32e40p_core_pr65 import check_config, expected_instances
from rtlprep.filelist import write_manifest


# Each command has its own measurement process so RUSAGE_CHILDREN cannot
# inherit a previous experiment's high-water mark.
MEASURE = """
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

path, *command = sys.argv[1:]
start = time.perf_counter()
proc = subprocess.run(command, timeout=130)
Path(path).write_text(json.dumps({
    "wall_seconds": round(time.perf_counter() - start, 6),
    "peak_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
}))
raise SystemExit(proc.returncode)
"""


def verify_cv32(native, legacy):
    actual = {row["path"]: row["module"] for row in native["instances"]}
    if actual != expected_instances() or len(actual) != len(native["instances"]):
        raise ValueError("Native CV32E40P hierarchy differs from the pinned PR65 oracle")

    def comparable(rows):
        return {r["path"]: (r["module"], r["parent"], {p["name"]: p["direction"] for p in r["ports"]})
                for r in rows}

    if comparable(native["instances"]) != comparable(legacy["instances"]):
        raise ValueError("Native and historical CV32E40P projections disagree on instances, parents or ports")
    return {"instance_matches": len(actual), "port_matches": native["counts"]["ports"]}


def verify_cva6(native, source):
    rows = {r["path"]: r for r in native["instances"]}
    if native["top"] != "cva6" or len(rows) != len(native["instances"]):
        raise ValueError("CVA6 hierarchy lacks unique paths")
    if "cva6.gen_cache_wb.i_cache_subsystem" in rows:
        raise ValueError("Inactive CVA6 writeback-cache branch present")
    for path, file, line in CLOCKS:
        port, = [p for p in rows[path]["ports"] if p["name"] == "clk_i"]
        where = port["source"]
        if (Path(where["file"]).relative_to(source).as_posix(), where["line"]) != (file, line):
            raise ValueError(f"CVA6 {path} clock declaration differs from the pinned anchor")
        if port["direction"] != "In" or port["packed_width"] != 1:
            raise ValueError(f"CVA6 {path} clock type differs")
        definition = Path(rows[path]["definition_source"]["file"]).relative_to(source).as_posix()
        if definition != file:
            raise ValueError(f"CVA6 {path} definition differs from its pinned source")
    ports = {p["name"]: p for p in rows["cva6"]["ports"]}
    if ports["hart_id_i"]["packed_width"] != 64:
        raise ValueError("CVA6 did not elaborate the expected RV64 port width")
    return {"source_clock_anchors": len(CLOCKS), "rv64_hart_id_bits": 64}


def run(cva6, cv32, out):
    if out.exists() or any(out.is_relative_to(path) for path in (cva6, cv32)):
        raise ValueError("Use a new output directory outside the official RTL checkouts")
    out.mkdir(parents=True)
    for relative, git_blob in CORE_PINS.items():
        if blob_bytes((cv32 / relative).read_bytes()) != git_blob:
            raise ValueError(f"CV32E40P blob mismatch: {relative}")
    sources = check_manifest((cv32 / MANIFEST).read_text())
    m32 = out / "cv32e40p.json"
    m32.write_text(json.dumps({"top": TOP, "sources": [str(cv32 / p) for p in sources],
                               "include_dirs": [str(cv32 / "rtl/include")]}))
    profiles = {CONFIG: out / "cva6-rv32.json", CONFIG64: out / "cva6-rv64.json"}
    for config, manifest in profiles.items():
        expected = expected_inventory(cva6, config)
        write_manifest(cva6 / ENTRY, root=cva6, top="cva6", output=manifest,
                       path_vars={"CVA6_REPO_DIR": str(cva6), "HPDCACHE_DIR": str(cva6 / HPD), "TARGET_CFG": config})
        compare(manifest, cva6, expected)

    def invoke(tool, manifest, label, expected):
        path = out / label
        path.mkdir()
        completed = subprocess.run(
            [sys.executable, "-c", MEASURE, str(path / "measurement.json"),
             sys.executable, "-m", "rtlprep", tool, str(manifest), "--out", str(path), "--timeout", "120"],
            capture_output=True, timeout=135,
        )
        if completed.returncode != expected:
            details = path / f"{tool}.stderr.log"
            raise ValueError(f"Unexpected {label} status: {completed.stdout!r} "
                             f"{details.read_bytes()[:4000] if details.exists() else completed.stderr!r}")
        return path, json.loads((path / "measurement.json").read_text())

    ref32, m_ref32 = invoke("index", m32, "cv32e40p-historical", 0)
    check_config(read_ast(ref32 / "elaborated_ast.json"))
    legacy = json.loads((ref32 / "rtl_index.json").read_text())
    native32, m_native32 = invoke("hierarchy", m32, "cv32e40p-native", 0)
    native64, m_native64 = invoke("hierarchy", profiles[CONFIG64], "cva6-rv64-native", 0)
    bad, _ = invoke("hierarchy", profiles[CONFIG], "cva6-rv32-refusal", 2)
    if (bad / "rtl_hierarchy.json").exists():
        raise ValueError("Refused RV32 elaboration left a hierarchy")
    errors = (bad / "hierarchy.stderr.log").read_text()
    if any(fragment not in errors for fragment in ("[-Wrange-select-reversed]", "[-Windex-oob]")):
        raise ValueError(f"RV32 refusal differs from the native compiler contrast: {errors}")

    cv32_native = json.loads((native32 / "rtl_hierarchy.json").read_text())
    cv64_native = json.loads((native64 / "rtl_hierarchy.json").read_text())
    oracle32 = verify_cv32(cv32_native, legacy)
    oracle64 = verify_cva6(cv64_native, cva6)
    again, _ = invoke("hierarchy", profiles[CONFIG64], "cva6-rv64-repeat", 0)
    if (native64 / "rtl_hierarchy.json").read_bytes() != (again / "rtl_hierarchy.json").read_bytes():
        raise ValueError("CVA6 hierarchy changed between identical runs")
    result = {
        "scope": "active_elaborated_instances_and_declared_ports",
        "cv32e40p": {"revision": COMMIT, "counts": cv32_native["counts"], **oracle32,
                    "historical_ast_bytes": (ref32 / "elaborated_ast.json").stat().st_size,
                    "native_hierarchy_bytes": (native32 / "rtl_hierarchy.json").stat().st_size,
                    "measurements": {"historical": m_ref32, "native": m_native32}},
        "cva6_rv64": {"configuration": CONFIG64,
                     "revision": expected_inventory(cva6, CONFIG64)["checkout_commits"]["."],
                     "counts": cv64_native["counts"], **oracle64,
                     "native_hierarchy_bytes": (native64 / "rtl_hierarchy.json").stat().st_size,
                     "deterministic_same_checkout": True, "measurements": {"native": m_native64}},
        "cva6_rv32": {"configuration": CONFIG, "status": "refused_without_projection"},
    }
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cva6", "cv32", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    a = parser.parse_args()
    print(json.dumps(run(a.cva6.resolve(), a.cv32.resolve(), a.out.resolve()), indent=2))


if __name__ == "__main__":
    main()
