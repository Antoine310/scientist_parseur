"""Measure strict CVA6 elaboration and bounded native hierarchy evidence."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from time import perf_counter

from rtlprep.analysis_budgets import DEFAULT_BUDGET
from rtlprep.filelist import write_manifest
from rtlprep.manifest import load_design
from rtlprep.runner import common_slang_args
from scripts.check_cva6_core_filelist import CONFIG, ENTRY, HPD, compare, expected_inventory

CONFIG64 = "cv64a6_imafdc_sv39"
VERSION = "slang version 12.1.0+42710c788"
# Oracle positions independently read from the pinned RTL declarations.
# For clk_i, the owning module is identified by its official definition.
CLOCKS = (
    ("cva6.i_frontend", "core/frontend/frontend.sv", 28),
    ("cva6.id_stage_i", "core/id_stage.sv", 32),
    ("cva6.issue_stage_i", "core/issue_stage.sv", 33),
    ("cva6.ex_stage_i", "core/ex_stage.sv", 38),
    ("cva6.ex_stage_i.lsu_i", "core/load_store_unit.sv", 35),
    ("cva6.commit_stage_i", "core/commit_stage.sv", 24),
    ("cva6.gen_cache_wt.i_cache_subsystem", "core/cache_subsystem/wt_cache_subsystem.sv", 39),
)
ABSENT = "cva6.gen_cache_wb.i_cache_subsystem.clk_i"
INTERFACE = (
    ("cva6.CVA6Cfg", "core/cva6.sv", 22, "config_pkg::cva6_cfg_t"),
    ("cva6.hart_id_i", "core/cva6.sv", 330, "logic[63:0]"),
    ("cva6.noc_req_o", "core/cva6.sv", 346, "cva6.noc_req_t"),
    ("cva6.noc_resp_i", "core/cva6.sv", 348, "cva6.noc_resp_t"),
)
DIAG32 = [
    {"severity": "error", "code": "RangeSelectReversed", "file": "core/cva6_mmu/cva6_mmu.sv", "line": 405,
     "column": 115, "message": "range of selection [31:34] from 'logic[31:0]' is reversed"},
    {"severity": "error", "code": "IndexOOB", "file": "core/cva6_mmu/cva6_tlb.sv", "line": 321,
     "column": 42, "message": "cannot refer to element 2 of 'logic[1:0][9:0]'"},
]
AST_LIMIT = DEFAULT_BUDGET.max_ast_bytes


def source_path(root: Path, path: str) -> str:
    return (root / path).resolve().relative_to(root).as_posix()


def diagnostics(root: Path, raw: bytes) -> list:
    values = []
    for entry in json.loads(raw):
        path, line, column = entry["location"].rsplit(":", 2)
        values.append({
            "severity": entry["severity"], "code": entry["code"],
            "file": source_path(root, path), "line": int(line), "column": int(column),
            "message": entry["message"],
        })
    return values


def verify_anchors(root: Path, raw: bytes) -> list:
    if len(raw) > 1024 * 1024:
        raise ValueError("Selected anchor JSON exceeds its own bound")
    # Slang 12.1 emits comma-separated objects for repeated --ast-json-scope.
    rows = json.loads(b"[" + raw + b"]")
    expected = [(path + ".clk_i", source, line, "logic") for path, source, line in CLOCKS]
    expected.extend(INTERFACE)
    anchors = []
    for row, (path, file, line, type_name) in zip(rows, expected, strict=True):
        name = path.rsplit(".", 1)[1]
        typ = re.sub(r"^[0-9]+ ", "", row["type"]).replace(" ", "")
        if (row["name"] != name or source_path(root, row["source_file"]) != file
                or row["source_line"] != line or typ != type_name):
            raise ValueError(f"Native scope disagrees with official declaration of {path}: {row}")
        if not re.search(r"\b" + name + r"\b", (root / file).read_text().splitlines()[line - 1]):
            raise ValueError(f"Independent source position disagrees for {path}")
        anchors.append({"path": path, "file": file, "line": line, "type": typ, "kind": row["kind"]})
    return anchors


def limited_ast(root, out, command):
    # The complete native compile is observed separately. Stop this extraction
    # once its artifact cannot be admitted by the unchanged RTLPrep AST budget.
    scopes = [path for path, _, _ in CLOCKS if not path.endswith(".lsu_i")]
    args = [arg for scope in scopes for arg in ("--ast-json-scope", scope)]
    with (out / "bounded-ast.stderr.log").open("wb") as errors:
        with subprocess.Popen(
            ["timeout", "--kill-after=5s", "120s", *command, "--quiet",
             "--ast-json", "/dev/stdout", "--ast-json-source-info", *args],
            stdout=subprocess.PIPE, stderr=errors, cwd=root,
        ) as process:
            size = 0
            while chunk := process.stdout.read(min(1024 * 1024, AST_LIMIT + 1 - size)):
                size += len(chunk)
                if size > AST_LIMIT:
                    process.stdout.close()
                    process.terminate()
                    process.wait(timeout=10)
                    return {
                        "status": "refused_on_byte_budget", "scope": scopes,
                        "limit_bytes": AST_LIMIT, "observed_at_least_bytes": size,
                    }
            if process.wait(timeout=10) != 0:
                raise RuntimeError("Large-scope AST export failed before the byte budget")
    raise ValueError(f"Large-scope output unexpectedly admitted at {size} bytes")


def run(root: Path, output: Path, timeout: int) -> dict:
    root, output = root.resolve(), output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("Use a new output directory outside the official RTL checkout")
    version = subprocess.check_output(["slang", "--version"], text=True, timeout=10).strip()
    if version != VERSION:
        raise ValueError(f"Expected {VERSION}, got {version}")

    inventories = {config: expected_inventory(root, config) for config in (CONFIG, CONFIG64)}
    a, b = [v["sources"] for v in inventories.values()]
    changes = [(x["path"], y["path"]) for x, y in zip(a, b, strict=True) if x != y]
    package = "core/include/{}_config_pkg.sv"
    if changes != [(package.format(CONFIG), package.format(CONFIG64))]:
        raise ValueError(f"Source order or configuration differs unexpectedly: {changes}")

    commands, results = {}, {}
    for config in inventories:
        dest = output / config
        manifest = dest / "design.json"
        write_manifest(root / ENTRY, root=root, top="cva6", output=manifest,
                       path_vars={"CVA6_REPO_DIR": str(root), "HPDCACHE_DIR": str(root / HPD), "TARGET_CFG": config})
        compare(manifest, root, inventories[config])
        commands[config] = ["slang", "--disable-instance-caching", *common_slang_args(load_design(manifest))]
        diagnostic_path = dest / "diagnostics.json"
        started = perf_counter()
        proc = subprocess.run([*commands[config], "--diag-json", str(diagnostic_path)],
                              cwd=root, capture_output=True, timeout=timeout)
        seconds = perf_counter() - started
        (dest / "elaboration.stdout.log").write_bytes(proc.stdout)
        (dest / "elaboration.stderr.log").write_bytes(proc.stderr)
        normalized = diagnostics(root, diagnostic_path.read_bytes())
        expect = (1, DIAG32) if config == CONFIG else (0, [])
        if (proc.returncode, normalized) != expect:
            raise ValueError(f"Unexpected strict elaboration outcome for {config}: {normalized}")
        results[config] = {"returncode": proc.returncode, "diagnostics": normalized,
                           "status": "refused" if normalized else "passed", "wall_seconds": round(seconds, 6)}

    command = commands[CONFIG64]
    names = [path + ".clk_i" for path, _, _ in CLOCKS] + [path for path, *_ in INTERFACE]
    scopes = [arg for path in names for arg in ("--ast-json-scope", path)]
    dump = ["--quiet", "--ast-json", "/dev/stdout", "--ast-json-source-info"]
    raw = subprocess.check_output([*command, *dump, *scopes], cwd=root, timeout=timeout)
    anchors = verify_anchors(root, raw)
    (output / "anchors.json.fragment").write_bytes(raw)
    absent = subprocess.check_output([*command, *dump, "--ast-json-scope", ABSENT], cwd=root, timeout=timeout)
    if absent.strip():
        raise ValueError("Inactive writeback-cache scope unexpectedly resolved")

    budget = limited_ast(root, output, command)
    for config, inventory in inventories.items():
        if expected_inventory(root, config) != inventory:
            raise ValueError(f"Official sources changed during {config}")
    summary = {
        "slang": version, "source_configurations": {k: v["sources"] for k, v in inventories.items()},
        "selected_core": "cva6", "native_elaboration": results, "native_anchor_sha256": sha256(raw).hexdigest(),
        "native_anchors": anchors, "negative_scope": ABSENT, "ast_admission": budget,
        "full_rtlprep_index": "not_run_for_rv64", "graph": "not_run",
    }
    (output / "core-elaboration.result.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    facts = run(args.source_root, args.out, args.timeout)
    print(json.dumps({key: value for key, value in facts.items() if key != "source_configurations"}))


if __name__ == "__main__":
    main()
