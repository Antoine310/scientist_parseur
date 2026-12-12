"""Check the restricted C.J destination-bit property at the exact complement."""
import argparse
from os.path import commonpath
from pathlib import Path
import re

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.completeness_delta import compare, snapshot
from rtlprep.completeness_observations import attach, check
from rtlprep.composed_packed_casts import audit_packed_casts
from scripts.run_cva6_compressed_decoder import CHILD_INSTANCE, TOP, WRAPPER, verify_pinned_sources
from scripts.run_packed_complement import JUMP, load


def observations(log):
    result = []
    for line in log.splitlines():
        if not line.startswith(b"CVA6JUMP"):
            continue
        match = re.fullmatch(rb"CVA6JUMP ([a-fA-F0-9]{8}) ([a-fA-F0-9]{8}) 1 0", line)
        check(match, "invalid C.J observation")
        word, decoded = [int(x, 16) for x in match.groups()]
        n = len(result)
        check(word == 0xa001 | (n << 2) and n < 2048, "wrong C.J stimulus")
        # Independent ISA oracle: C.J expands to JAL with rd=x0.
        result.append((n, 0, (decoded >> 7) & 1))
    check(len(result) == 2048, "incomplete C.J population")
    return result


def qualify(cva6, slang, simulation):
    sources, status = verify_pinned_sources(cva6.resolve())
    root = Path(commonpath([s.parent for s in [*sources, WRAPPER]]))
    names = [s.relative_to(root).as_posix() for s in [*sources, WRAPPER]]
    baseline = load(slang / "completeness.json")
    config = baseline["configuration"]
    check(status == "verified_exact_commit" and config["top"] == TOP and not config["defines"]
          and config["declared_sources"] == names and config["instance_caching"] is False
          and config["include_dirs"] == [str(Path(names[0]).parent)]
          and config["opened_files_sha256"] == {p: file_sha(root / p) for p in names},
          "wrong C.J configuration")
    info = load(simulation / "summary.json")["cva6"]
    path = simulation / "cva6/simulation.log"
    check(info["trace_sha256"] == file_sha(path) and info["fixture_sha256"] == file_sha(WRAPPER)
          and info["bench_sha256"] == file_sha(JUMP) and info["tool"].startswith("Verilator 5.040 ")
          and baseline["ast_sha256"] == file_sha(slang / "elaborated_ast.json"), "C.J provenance mismatch")
    for view in baseline["views"].values():
        check(view["sha256"] == file_sha(slang / view["file"]), "C.J view mismatch")
    ast = read_ast(slang / "elaborated_ast.json")
    index, graph = (load(slang / f"rtl_{stem}.json") for stem in ("index", "dependencies"))
    candidates = [r for r in audit_capture(ast, index, graph)["items"] if r["rhs_kind"] == "Concatenation"]
    row, = [r for r in audit_packed_casts(ast, index, candidates, enable_complement=True)["items"]
            if r["source"]["line"] == 708 and r["instance"] == CHILD_INSTANCE]
    check(row == info["candidate"], "changed static C.J candidate")
    candidate = row["candidate"]
    position, = [p for p in candidate["positions_lsb_first"] if p["target_bit"] == 7]
    site, = [s["ast_path"] for s in candidate["stages"] if s["mode"] == "bitwise_not"]
    key = info["reference_occurrence"]
    entry = snapshot(baseline)[key]
    check(entry["source"] == {"file": names[-2], "line": 719, "column": 15}
          and at(ast, site)["op"] == "BitwiseNot" and candidate["target"]["signal"] == CHILD_INSTANCE + ".instr_o"
          and position["origin"] == {"kind": "bit", "ast_path": site + "/operand",
                                     "signal": CHILD_INSTANCE + ".instr_i", "outer_packed_indices": [],
                                     "bit": 15, "inverted": True}, "wrong C.J relation")
    trace = path.read_bytes()
    pairs = observations(trace)
    after = attach(baseline, key, configuration_id=baseline["configuration_id"], family="unary_operator",
                   path=site, property_name="C.J expansion: instr_o[7] == ~instr_i[15] == 0",
                   premises=["binary C.J only, payload 0..2047", "compressed and legal",
                             "input bit 15 fixed at 1", "port observation only, no execution inference"],
                   trace=trace, tool=info["tool"], bench_sha256=info["bench_sha256"], comparisons=pairs)
    return {"delta": compare(baseline, after), "constant_zero_indistinguishable": True,
            "noninverted_model_mismatches": sum(actual != 1 for _, _, actual in pairs)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cva6", "slang", "simulation", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    receipt = qualify(args.cva6, args.slang, args.simulation)
    write_json(args.out, receipt)
    check(receipt["noninverted_model_mismatches"] == 2048, "C.J port counterexample")
