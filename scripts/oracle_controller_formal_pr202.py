"""Verify exact symbolic wiring and explain the monitor mutant's witness."""
import re

from scripts.oracle_controller_formal_pr199 import witness_values

COVER_SCOPE = ("controller_nba_harness_pr202", "events")
MUTANT_SCOPE = ("controller_nba_harness_pr202_mutant", "altered", "events")


def verify_wiring(ports, cluster, pulp, probe, harness):
    decl = r"(?m)^\s*(?:\(\* anyseq \*\) wire|input logic)\s+(?:\[(\d+):0\]\s+)?(\w+)\b"
    for text in (probe, harness):
        gathered = [(name, 1 if high == "" else int(high) + 1) for high, name in re.findall(decl, text)]
        assert len(gathered) == len(ports) and dict(gathered) == ports
        assert [(a, b) for a, b in re.findall(r"(?m)^\s*\.(\w+)\((\w+)\)", text)
                if a not in ("d", "q")] == [(n, n) for n in ports
                                            if n != "current_priv_lvl_i" or text == harness]
    assert ".current_priv_lvl_i(cv32e40p_pkg::PrivLvl_t'(current_priv_lvl_i))" in probe
    assert f"#(.COREV_CLUSTER({cluster}), .COREV_PULP({pulp}), .FPU(0))" in probe
    assert re.findall(r"assign (\w+)\s*=\s*dut\.(\w+);", probe) == [("d", "ctrl_fsm_ns"), ("q", "ctrl_fsm_cs")]
    assert len(ports) == 64 and sum(ports.values()) == 301


def verify_mutant(text):
    rows = witness_values(text, MUTANT_SCOPE, ("rst_n", "clk", "d", "q", "checked_q"))
    assert rows[0]["rst_n"] == 0 and all(r["checked_q"] == r["d"] for r in rows)
    violations = []
    for i, (before, after) in enumerate(zip(rows, rows[1:]), 1):
        if before["rst_n"] != after["rst_n"]:
            assert before["clk"] == after["clk"]
        if not after["rst_n"]:
            real = mutant = 0
        elif not before["clk"] and after["clk"]:
            real = mutant = before["d"]
        else:
            real, mutant = before["q"], before["checked_q"]
        assert after["q"] == real
        if after["checked_q"] != mutant:
            violations.append(i)
    assert violations
    return violations[0]
