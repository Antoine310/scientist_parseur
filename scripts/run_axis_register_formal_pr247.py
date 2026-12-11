"""Prove the pinned AXI-Stream skid buffer against a port-level queue oracle."""
import argparse
import json
from pathlib import Path
import re

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.oracle_axis_register_pr247 import BAD_TOP, GOALS, TOP, replay
from scripts.rtl_fixtures import load_lock, verify_checkout
from scripts.run_reset_formal_pr48 import FIXTURES, config, task

ENTRY = next(row for row in load_lock() if row["repository"] == "alexforencich/verilog-axis")
RTL = "rtl/axis_register.v"
PROPERTY = FIXTURES / f"{TOP}.sv"
TASKS = {
    "prove": (TOP, "abc", "pdr", "PASS", 0),
    "cover": (TOP, "smtbmc", "bitwuzla", "PASS", 0),
    "bmc": (BAD_TOP, "smtbmc", "bitwuzla", "FAIL", 2),
}
DEPTH = 18


def interpret(read, hashes, assertion_line):
    """Check engine receipts and independently replay the reported VCDs."""
    summary = json.loads(read("summary.json"))
    require(summary["upstream_commit"] == ENTRY["commit"] and summary["blob_sha1"] == ENTRY["blobs"][RTL],
            "AXI-Stream pin")
    require(summary["parameters"] == {"REG_TYPE": 2, "DATA_WIDTH": 16, "KEEP_WIDTH": 2,
                                     "ID_WIDTH": 2, "DEST_WIDTH": 2, "USER_WIDTH": 2},
            "AXI-Stream proof configuration")
    require(summary["tasks"].keys() == TASKS.keys(), "formal task inventory")
    for mode, (top, backend, engine, status, code) in TASKS.items():
        record = summary["tasks"][mode]
        traces = record["traces"]
        expected = {"prove": [], "cover": [f"work/engine_0/trace{i}.vcd" for i in range(3)],
                    "bmc": ["work/engine_0/trace.vcd"]}[mode]
        require(traces == expected, f"trace inventory for {mode}")
        require(record["source_sha256"] == hashes and
                (record["mode"], record["sby_status"], record["returncode"]) == (mode, status, code),
                f"task identity for {mode}")
        require(read(f"{mode}/task.sby").decode()
                == config(mode, list(hashes), top, depth=DEPTH, engine=engine, backend=backend),
                f"SBY configuration for {mode}")
        require(read(f"{mode}/work/status").decode().split()[0] == status, f"raw status for {mode}")
        log = read(f"{mode}/console.log").decode()
        require(f"DONE ({status}, rc={code})" in log, f"SBY log verdict for {mode}")
        if mode == "prove":
            require("engine_0 (abc pdr) returned PASS" in log and "Property proved." in log, "PDR proof")
        if mode == "bmc":
            require(re.search(rf"Assert failed in {BAD_TOP}\.test: {TOP}\.sv:{assertion_line}\.", log),
                    "BMC failed the expected payload comparison")
        facts = {trace: replay(read(f"{mode}/{trace}").decode(), bad_oracle=mode == "bmc") for trace in traces}
        require(record["witnesses"] == facts, f"independent trace replay for {mode}")
        if mode == "cover":
            require(len(facts) == len(GOALS) and sorted(r["goals"] for r in facts.values())
                    == [[label] for label in sorted(GOALS)], "cover goal reconciliation")
    return summary


def property_line(path):
    line, = [i for i, text in enumerate(path.read_text().splitlines(), 1)
             if text.strip() == "assert(output_beat == front);"]
    return line


def execute(root, out):
    root, out = root.resolve(), out.resolve()
    require(__debug__, "active assertions required by trace replay")
    require(not out.exists() and not out.is_relative_to(root), "new disjoint output directory required")
    verify_checkout(root, ENTRY)
    sources = [root / RTL, PROPERTY]
    hashes = {p.name: file_sha(p) for p in sources}
    results = {}
    for mode, (top, backend, engine, _, _) in TASKS.items():
        record = task(out / mode, sources, top, mode, depth=DEPTH, engine=engine, backend=backend)
        record["witnesses"] = {
            path: replay((out / mode / path).read_text(), bad_oracle=mode == "bmc")
            for path in record["traces"]
        }
        results[mode] = record
    summary = {
        "upstream_commit": ENTRY["commit"], "blob_sha1": ENTRY["blobs"][RTL],
        "parameters": {"REG_TYPE": 2, "DATA_WIDTH": 16, "KEEP_WIDTH": 2,
                       "ID_WIDTH": 2, "DEST_WIDTH": 2, "USER_WIDTH": 2},
        "scope": "synchronous skid buffer safety at the AXI-Stream ports",
        "assumptions": ["initial rising edge resets", "upstream holds a pending beat until handshake",
                        "two-state formal model"],
        "limits": ["single configuration; no eventual-delivery, physical timing, or broader AXI compliance claim"],
        "tasks": results,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    verified = interpret(lambda name: (out / name).read_bytes(), hashes, property_line(PROPERTY))
    require(hashes == {p.name: file_sha(p) for p in sources}, "sources changed")
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(execute(args.source_root, args.out), indent=2))


if __name__ == "__main__":
    main()
