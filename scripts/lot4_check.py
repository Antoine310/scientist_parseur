"""Generate and execute isolated miters for two allowlisted projections."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys

from rtlprep.native_ledger import require
from scripts.lot3_hybrid import inputs
from scripts.lot4_oracles import (
    FWD_SIM, PROCESSES, excerpt, forwarding, register_harness, register_sim,
)
from scripts.lot4_temporal import contract_bytes, extract


def equation(contract: dict) -> str:
    """Emit only for pinned rules extracted by this script, never user text."""
    result = contract["target"]
    for route in contract["routes"]:
        if route["last"] is None:
            continue
        tests = []
        for i, side in route["when"].items():
            condition = "".join(contract["tests"][str(i)]["predicate"])
            tests.append(("!" if side == "no" else "") + "(" + condition + ")")
        rhs = "".join(contract["writes"][str(route["last"])]["rhs"])
        result = f"({' && '.join(tests)}) ? ({rhs}) : ({result})"
    return result


def execute(folder: Path, label: str, args: list[str], expected: str) -> None:
    log = folder / (label + ".log")
    with log.open("xb") as target:
        status = subprocess.run(args, cwd=folder, stdout=target, stderr=subprocess.STDOUT, timeout=180)
    require(status.returncode == 0 and expected in log.read_text(), "check " + label)
    print(label, expected or "compiled", flush=True)


def check(reports: Path, cv32: Path, cva6: Path, out: Path) -> None:
    out.mkdir()
    cv = inputs(reports, "cv32e40p")
    registers = extract(cv32, cv, "cv32e40p")
    rules = registers["registers"]
    models = {r["target"]: equation(r) for r in rules}
    blocks = "\n".join(excerpt(cv32, cv["nba-decisions"]["checksums"], f"rtl/cv32e40p_{name}.sv", a, b)
                       for name, spans in PROCESSES.items() for a, b in spans)
    rv = inputs(reports, "cva6-rv64")
    overlay = extract(cva6, rv, "cva6-rv64")
    rule = overlay["overlay"]
    require([p[1] for p in rule["span"]] == [536, 547], "forwarding lines")
    block = excerpt(cva6, rv["nba-decisions"]["checksums"], rule["file"], 536, 547)
    for negative in (False, True):
        tag = "_mutant" if negative else ""
        for name, code, frontend, proof in (
            ("regs", register_harness(blocks, models, negative), "read_verilog -sv",
             "prep -top registers; async2sync; opt; sat -seq 2 -set-at 2 rst_n 1 -prove-skip 1"),
            ("fwd", forwarding(block, negative), "read_slang --top local_fwd", "prep -top local_fwd; sat"),
        ):
            label = name + tag
            path = out / (label + ".sv")
            path.write_text(code)
            option = "-falsify" if negative else "-verify"
            cmd = f"{frontend} {path.name}; {proof} {option} -prove ok 1 -show-inputs"
            execute(out, label, ["yosys", "-m", "slang", "-p", cmd],
                    "model found: FAIL!" if negative else "no model found: SUCCESS!")
    (out/"tb_regs.sv").write_text(register_sim())
    (out/"tb_fwd.sv").write_text(FWD_SIM)
    execute(out, "iverilog", ["iverilog", "-g2012", "-s", "tb", "-o", "sim", "regs.sv", "tb_regs.sv"], "")
    execute(out, "events", ["vvp", "sim"], "PASS registers 4100")
    execute(out, "verilator", ["verilator", "--binary", "--timing", "-j", "4", "--top-module", "tb",
                               "fwd.sv", "tb_fwd.sv"], "")
    execute(out, "vectors", ["./obj_dir/Vtb"], "PASS forward 8192")
    evidence = dict(schema="local_temporal_checks_v1",
                    contracts={name: sha256(contract_bytes(value)).hexdigest()
                               for name, value in (("cv32e40p", registers), ("cva6-rv64", overlay))},
                    harnesses={p.name: sha256(p.read_bytes()).hexdigest() for p in out.glob("*.sv")},
                    local_binary_sat={"regs": "one_sampled_step", "fwd": "combinational"},
                    counterexamples=["regs_mutant", "fwd_mutant"],
                    simulations={"iverilog_edges": 4100, "verilator_vectors": 8192})
    (out / "evidence.json").write_text(json.dumps(evidence, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
