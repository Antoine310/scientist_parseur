"""Reconcile a symbolic standalone-controller interface before proving state register events."""
import argparse
import json
from math import prod
from pathlib import Path
import re
import subprocess
import tempfile

from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, PKG, materialize
from scripts.oracle_controller_formal_pr199 import cover_transition
from scripts.oracle_controller_formal_pr202 import COVER_SCOPE, verify_mutant, verify_wiring
from scripts.oracle_writer_inventory_pr195 import CONTROLLER
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import sources
from scripts.run_reset_formal_pr48 import FIXTURES, task

ROOT = FIXTURES.parents[1]
PROBE = "controller_nba_probe_pr202"
TOP = "controller_nba_harness_pr202"
CONFIGS = ((0, 0), (0, 1), (1, 0), (1, 1))


def input_widths(source):
    source = re.sub(r"//[^\n]*", "", source)
    match, = re.findall(r"(?ms)^module cv32e40p_controller import cv32e40p_pkg::\*;\s*"
                        r"#\([^)]*\)\s*^\(\s*(.*?)^\);", source)
    ports = {}
    for declaration in match.split(","):
        declaration = declaration.strip()
        if not declaration.startswith("input "):
            if not declaration.startswith("output "):
                raise ValueError(f"unsupported controller port declaration: {declaration}")
            continue
        found = re.fullmatch(r"input\s+(logic|PrivLvl_t)\s*((?:\[\d+:0\]\s*)*)([A-Za-z_]\w*)", declaration)
        if found is None:
            raise ValueError(f"unsupported controller input declaration: {declaration}")
        typ, dims, name = found.groups()
        if name in ports or (typ == "PrivLvl_t" and (dims or name != "current_priv_lvl_i")):
            raise ValueError(f"unexpected controller input: {name}")
        ports[name] = 2 if typ == "PrivLvl_t" else prod(int(h) + 1 for h in re.findall(r"\[(\d+):0\]", dims))
    return ports


def verify_widths(ports, package):
    """Compare the parsed port layout with the reviewed independent width oracle."""
    wide = {
        "pc_id_i": 32, "hwlp_start_addr_i": 64, "hwlp_end_addr_i": 64, "hwlp_counter_i": 64,
        "ctrl_transfer_insn_in_id_i": 2, "ctrl_transfer_insn_in_dec_i": 2, "irq_id_ctrl_i": 5,
        "current_priv_lvl_i": 2, "regfile_alu_waddr_id_i": 6, "regfile_waddr_ex_i": 6,
    }
    assert re.search(r"typedef enum logic \[1:0\]\s*\{[^}]+\}\s*PrivLvl_t\s*;", package)
    assert len(ports) == 64 and {k: v for k, v in ports.items() if v != 1} == wide
    assert all(ports.get(n) == 1 for n in ("clk", "clk_ungated_i", "rst_n"))


def generate(ports, cluster, pulp):
    def vector(width):
        return f"[{width - 1}:0] " if width > 1 else ""

    inputs = [f"    input logic {vector(width)}{name}" for name, width in ports.items()]
    probe = f"module {PROBE}(\n" + ",\n".join([*inputs, "    output logic [4:0] d, q"]) + "\n);\n"
    connections = [f"        .{n}({n})" if n != "current_priv_lvl_i"
                   else f"        .{n}(cv32e40p_pkg::PrivLvl_t'({n}))" for n in ports]
    probe += (f"    cv32e40p_controller #(.COREV_CLUSTER({cluster}), .COREV_PULP({pulp}), .FPU(0)) dut (\n"
              + ",\n".join(connections) + "\n    );\n"
              "    assign d = dut.ctrl_fsm_ns;\n    assign q = dut.ctrl_fsm_cs;\nendmodule\n")
    declarations = "\n".join(f"    (* anyseq *) wire {vector(width)}{n};" for n, width in ports.items())
    symbolic = ",\n".join(f"        .{n}({n})" for n in ports)
    harness = (f"module {TOP} #(parameter BYPASS_REGISTER = 1'b0) ();\n"
               f"{declarations}\n    wire [4:0] d, q;\n    {PROBE} dut (\n{symbolic},\n"
               "        .d(d), .q(q)\n    );\n"
               "    controller_nba_events_pr202 #(BYPASS_REGISTER) events(clk, rst_n, d, q);\n"
               "endmodule\n"
               f"module {TOP}_mutant;\n    {TOP} #(1'b1) altered();\nendmodule\n")
    return probe, harness


def execute(out, official=None):
    out = out.resolve()
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    if ("official_sources" in out.parts or out.is_relative_to(upstream) or upstream.is_relative_to(out)
            or official is not None and (out.is_relative_to(official) or official.is_relative_to(out))):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {PKG: entry["blobs"][PKG], CONTROLLER: EXTRA_BLOBS[CONTROLLER]}
    summary = {"status": "failed", "scope": "pinned_controller_symbolic_binary_inputs",
               "upstream_commit": COMMIT, "official_git_blobs": pins,
               "assumptions": ["reset_asserted_initially", "clock_stable_when_reset_changes"],
               "cpu_reachability": "not_proven", "profiles": {}}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry)
        rtl = sources(official, pins)
        ports = input_widths(rtl[1].read_text())
        verify_widths(ports, rtl[0].read_text())
        summary["input_widths"] = ports
        summary["symbolic_bits"] = sum(ports.values())
        property_text = (FIXTURES / "controller_nba_events_pr202.sv").read_text()
        plugin = "No such command" in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
        for cluster, pulp in CONFIGS:
            key = f"cluster{cluster}-pulp{pulp}"
            profile = {"parameters": {"COREV_CLUSTER": cluster, "COREV_PULP": pulp, "FPU": 0}, "tasks": {}}
            summary["profiles"][key] = profile
            output = work / key
            output.mkdir()
            probe, harness = generate(ports, cluster, pulp)
            verify_wiring(ports, cluster, pulp, probe, harness)
            probe_path = output / f"{PROBE}.sv"
            property_path = output / f"{TOP}.sv"
            probe_path.write_text(probe)
            property_path.write_text(property_text + "\n" + harness)
            for mode, suffix, expected in (("prove", "", "passed"), ("cover", "", "passed"),
                                           ("bmc", "_mutant", "expected_counterexample")):
                result = task(output / mode, [*rtl, probe_path, property_path], TOP + suffix, mode,
                              plugin=plugin, slang_top=PROBE)
                profile["tasks"][mode] = result
                assert result["status"] == expected
                design_log = (output / mode / "work/model/design.log").read_text()
                assert "Warning: input port " not in design_log and "is used but has no driver" not in design_log
                if mode == "cover":
                    result["transitions"] = {p: cover_transition((output / mode / p).read_text(), COVER_SCOPE)
                                             for p in result["traces"]}
                    assert len(result["transitions"]) == len(set(result["transitions"].values())) == 3
                if mode == "bmc":
                    trace, = result["traces"]
                    result["first_violation"] = verify_mutant((output / mode / trace).read_text())
        sources(official, pins)
        if official.parent == work:
            verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        path = work / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    execute(args.out, args.source_root.resolve() if args.source_root else None)
