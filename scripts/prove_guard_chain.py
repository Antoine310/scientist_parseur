"""Bounded synchronous check of the fixture and a priority countermodel."""
import argparse
from pathlib import Path
import re
import subprocess

from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json

ROOT = Path(__file__).resolve().parents[1]
RTL = "tests/fixtures/guard_chain.sv"
MITER = "tests/fixtures/guard_chain_miter.sv"
COMMAND = (f"read_verilog -sv {RTL} {MITER}; prep -top guard_chain_miter -flatten; "
           "sat -seq 3 -prove mismatch 0 -verify; "
           "sat -seq 3 -prove mutant_mismatch 0 -falsify -show-ports")


def validate(log):
    if (log.count("SAT proof finished - no model found: SUCCESS!") != 1
            or log.count("SAT proof finished - model found: FAIL!") != 1
            or log.count("Final init constraint equation: \\valid = 1'0") != 2):
        raise ValueError("unexpected proof or initialization")
    states = [{}, {}, {}]
    for cycle, pin, bit in re.findall(r"^\s*([123])\s+\\(\w+)\s+[01]\s+[01]\s+([01])$", log, re.M):
        state = states[int(cycle)-1]
        if pin in state:
            raise ValueError("duplicate witness pin")
        state[pin] = int(bit)
    divergent = []
    for edge, (before, after) in enumerate(zip(states, states[1:]), 1):
        first = before["enable"] and before["allow"]
        override = before["override_i"]
        data = 1 - before["source"]
        result = before["result"]
        if first:
            result = data
        if override:
            result = before["alt"]
        conflict = bool(first and override and data != before["alt"])
        if after["result"] != result or after["mismatch"] or after["mutant_mismatch"] != conflict:
            raise ValueError("witness violates transfer oracle")
        if conflict:
            divergent.append(edge)
    if not divergent:
        raise ValueError("missing priority counterexample")
    return {"divergent_mutant_edges": divergent, "witness": states}


def prove(out):
    out.mkdir(parents=True)
    tool = subprocess.check_output(["yosys", "-V"], text=True, timeout=10).strip()
    log = out / "yosys.log"
    with log.open("w") as stream:
        subprocess.run(["yosys", "-p", COMMAND], cwd=ROOT, timeout=60, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)
    result = validate(log.read_text())
    write_json(out / "proof.json", {**result, "tool": tool, "command": COMMAND,
                                    "scope": "two_synchronous_transitions_binary_unconstrained_initial_q",
                                    "log_sha256": file_sha(log),
                                    "sources": {name: file_sha(ROOT / name) for name in (RTL, MITER)}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    prove(parser.parse_args().out)
