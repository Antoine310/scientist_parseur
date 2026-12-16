"""Evaluator-only cross-checks for the public binary pilot. No agent or model."""
import argparse
from contextlib import redirect_stdout
import sys
import json
from pathlib import Path

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_agent_packets import build
from scripts.run_rq3_dry import prepare
from scripts.score_rq3_pilot import PINS, references


def validate_facts(facts: dict, width: int, clear_last: bool) -> int:
    """Compare the projected program with the direct binary next-state equation."""
    require(set(facts) == {"file", "domain", "signals", "continuous", "event",
                           "nba_in_source_order", "resolution"} and facts["file"] == "pilot.sv",
            "fact fields")
    require(facts["event"] == {"line": 7, "posedge": "clk"} and
            facts["domain"] == "binary_stable_inputs" and
            facts["resolution"] == "last_enabled_write_else_hold", "semantics")
    names = facts["signals"]
    require(len(names) == 10 and all(set(n) == {"role", "line", "column", "bits"}
                                    for n in names.values()), "signal fields")
    for line, signals in enumerate(("clk reset load clear invert", "d q", "chosen step result"), 1):
        for name in signals.split():
            role = "internal" if line == 3 else "output" if name == "q" else "input"
            require((names[name]["line"], names[name]["bits"], names[name]["role"]) ==
                    (line, 1 if line == 1 else width, role), "declaration")
    fields = {"line", "target", "expression"}
    require(all(set(r) == fields for r in facts["continuous"]) and
            all(set(w) == fields | {"when"} for w in facts["nba_in_source_order"]), "write fields")
    require([(r["line"], r["target"], r["expression"]) for r in facts["continuous"]] ==
            [(4, "chosen", "invert?~d:d"), (5, "step", "chosen+1'b1"), (6, "result", "step")],
            "combinational program")
    writes = facts["nba_in_source_order"]
    require([w["line"] for w in writes] == [8, 10, 11] and
            all(w["target"] == "q" and w["expression"] in ("result", "'0") for w in writes),
            "writers")
    size = 1 << width
    count = 0
    for ctrl in range(16):
        pins = {k: (ctrl >> i) & 1 for i, k in enumerate(("invert", "clear", "load", "reset"))}
        active = [w for w in writes if all(pins[k] == v for k, v in w["when"].items())]
        expected_lines = [8] if ctrl & 8 else sorted(
            ([10 if clear_last else 11] if ctrl & 4 else []) +
            ([11 if clear_last else 10] if ctrl & 2 else []))
        require([w["line"] for w in active] == expected_lines, "enabled writer order")
        for d in range(size):
            chosen = (~d if pins["invert"] else d) & (size - 1)
            result = (chosen + 1) & (size - 1)
            scheduled = [result if w["expression"] == "result" else 0 for w in active]
            for old in range(size):
                observed = scheduled[-1] if scheduled else old
                if ctrl & 8 or ctrl & 2 and (clear_last or not ctrl & 4):
                    target = 0
                elif ctrl & 4:
                    target = (-d if ctrl & 1 else d + 1) % size
                else:
                    target = old
                require(observed == target, "binary transition")
                count += 1
    return count


def check(conditions: Path, oracle: Path) -> dict:
    refs = references(oracle)
    report = build(conditions)
    with redirect_stdout(sys.stderr):  # keep evaluator ACCESS records out of the JSON result
        inputs, costs = prepare(conditions)
    require(report["dispatch"] is False and len(report["packets"]) == 16, "scope")
    counts = {}
    for variant in PINS:
        facts = report["packets"][variant+"-A"]["arms"]["B"]["representation"]
        counts[variant] = validate_facts(facts, int(variant[1]), variant.endswith("-1"))
        for q in "ABCD":
            packet = report["packets"][variant+"-"+q]
            require(packet["source_sha256"] == refs[variant, q]["source_sha256"], "reference")
            base = parse_json(inputs[variant, q, "A"][1])
            for name, anchor in facts["signals"].items():
                line = base["rtl"].splitlines()[anchor["line"]-1]
                require(line[anchor["column"]-1:].startswith(name), "physical column")
            rich = parse_json(inputs[variant, q, "C"][1])
            page, *paths = rich["mcp"]
            require(page["total"] == 6 and len(paths) == 2, "live responses")
            calls = [dict(name="rtl_native_sites", arguments={"family": "assignment"})]
            for path in paths:
                calls.append(dict(name="rtl_native_chain", arguments={"instance": path["instance"],
                                                                      "slot": path["slot"]}))
            stripped = {k: v for k, v in base.items() if k != "rtl"}
            b = dict(stripped, representation=facts)
            require(packet["arms"] == dict(A=base, B=b, C=dict(base, representation=facts),
                                           D=dict(b, allowed_calls=calls)), "arm separation")
    return dict(binary_cases=counts, mcp_calls=sum(c["calls"] for c in costs), bytes=report["bytes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    parser.add_argument("oracle", type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), sort_keys=True))
