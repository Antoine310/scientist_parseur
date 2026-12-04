"""Exhaustively simulate and prove forwarding controls in the official controller."""
import argparse
import json
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.cv32e40p_pr63 import COMMIT, EXTRA_BLOBS, PKG, materialize
from scripts.oracle_forwarding_priority_pr223 import PINS, expected, replay
from scripts.oracle_writer_inventory_pr195 import CONTROLLER
from scripts.rtl_fixtures import load_lock, run, safe_path, verify_checkout
from scripts.run_controller_formal_pr199 import ROOT, sources
from scripts.run_controller_formal_pr202 import input_widths, verify_widths
from scripts.run_reset_formal_pr48 import FIXTURES

PROBE = "forwarding_probe_pr223"
TOP = "forwarding_priority_pr223"
BENCH = "forwarding_priority_sim_pr223"
SCOPE = "pinned_controller_id_forwarding_selectors"


def generate(ports, outputs):
    assert all(ports[key] == 1 for key in PINS)
    values = {name: f"{width}'b0" for name, width in ports.items()}
    values.update(dict.fromkeys(outputs, ""))
    values["current_priv_lvl_i"] = "cv32e40p_pkg::PRIV_LVL_U"
    values.update({pin: f"vector[{i}]" for i, pin in enumerate(PINS)})
    values.update({f"operand_{port}_fw_mux_sel_o": f"selected[{2*i} +: 2]" for i, port in enumerate("abc")})
    connections = ",\n".join(f"        .{pin}({value})" for pin, value in values.items())
    return (f"module {PROBE}(input logic [9:0] vector, output logic [5:0] selected);\n"
            "    cv32e40p_controller #(.COREV_CLUSTER(0), .COREV_PULP(0), .FPU(0)) ctrl (\n"
            + connections + "\n    );\nendmodule\n")


def output_ports(source):
    blanked = re.sub(r"//[^\n]*", "", source)
    ports = re.findall(r"(?m)^\s*output logic\s*(?:\[\d+:0\]\s*)?(\w+)\s*[,\n]", blanked)
    assert len(ports) == len(set(ports)) == 44
    assert {f"operand_{port}_fw_mux_sel_o" for port in "abc"} <= set(ports)
    return ports


def witness(log):
    assert "SAT proof finished - model found: FAIL!" in log
    pairs = re.findall(r"(?m)^\s*\\(vector|observed)\s+(\d+)\s+[0-9a-f]+\s+[01]+\s*$", log)
    data = {key: int(value) for key, value in pairs}
    assert len(pairs) == 2 and data.keys() == {"vector", "observed"}
    vector = data["vector"]
    selected = [(data["observed"] >> (2*i)) & 3 for i in range(3)]
    assert selected == expected(vector) and selected != expected(vector, mutant=True)
    return {"vector": vector, "selected": selected, "mutant": expected(vector, mutant=True)}


def record(command, work, name):
    result = subprocess.run(command, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=180, check=False)
    (work / name).write_text(result.stdout)
    result.check_returncode()
    return result.stdout


def execute(out, official, formal):
    entry, = [e for e in load_lock() if e["repository"] == "openhwfoundation/cv32e40p"]
    upstream = safe_path(ROOT, entry["destination"])
    roots = [upstream] if official is None else [upstream, official]
    if "official_sources" in out.parts or any(out.is_relative_to(t) or t.is_relative_to(out) for t in roots):
        raise ValueError("output must be disjoint from official RTL")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    pins = {PKG: entry["blobs"][PKG], CONTROLLER: EXTRA_BLOBS[CONTROLLER]}
    summary = {"status": "failed", "scope": SCOPE, "upstream_commit": COMMIT, "official_git_blobs": pins,
               "parameters": {"COREV_CLUSTER": 0, "COREV_PULP": 0, "FPU": 0}}
    try:
        if official is None:
            run(ROOT, install=True, entries=[entry])
            official = work / "official_sources"
            materialize(upstream, official, entry)
        rtl = sources(official, pins)
        ports = input_widths(rtl[1].read_text())
        verify_widths(ports, rtl[0].read_text())
        names = [p.name for p in rtl] + [PROBE + ".sv"]
        for path in rtl:
            copyfile(path, work / path.name)
        (work / names[-1]).write_text(generate(ports, output_ports(rtl[1].read_text())))
        top = TOP if formal else BENCH
        copyfile(FIXTURES / f"{top}.sv", work / f"{top}.sv")
        names.append(f"{top}.sv")
        summary["inputs"] = list(PINS)
        if formal:
            available = "No such command" not in subprocess.check_output(["yosys", "-Q", "-T", "-p", "help read_slang"], text=True)
            path = "" if available else "plugin -i slang; "
            for mutant in (0, 1):
                expr = (f"{path}read_slang --top {TOP} -G MUTATE_PRIORITY={mutant} {' '.join(names)}; "
                        "flatten; opt_clean; sat " + ("" if mutant else "-verify ") +
                        "-prove match 1 -show vector -show observed")
                log = record(["yosys", "-p", expr], work, "mutant.log" if mutant else "proof.log")
                if mutant:
                    summary["mutant"] = witness(log)
                else:
                    assert "SAT proof finished - no model found: SUCCESS!" in log
                    summary["proof"] = "unsat_mismatch"
        else:
            version = subprocess.check_output(["verilator", "--version"], text=True).strip()
            assert version.startswith("Verilator 5.040 ")
            # The pinned RTL contains legacy width warnings on this isolated wrapper.
            record(["verilator", "--binary", "--timing", "-Wno-fatal", "--top-module", BENCH,
                    "--Mdir", "model", *names], work, "build.log")
            assert "%Warning-PINMISSING:" not in (work / "build.log").read_text()
            summary["simulation"] = {"verilator": version, **replay(record(["model/V" + BENCH], work, "simulation.log"))}
        summary["files"] = {name: file_sha(work / name) for name in names + [p.name for p in work.glob("*.log")]}
        sources(official, pins)
        if official.parent == work:
            verify_checkout(upstream, entry)
        summary["status"] = "passed"
    finally:
        report = work / "summary.json"
        report.write_text(json.dumps(summary, indent=2) + "\n")
        print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    execute(args.out.resolve(), args.source_root.resolve() if args.source_root else None, args.formal)
