"""Check packed complements on a binary fixture and official CVA6 C.J ports."""
import argparse
from itertools import product
import json
from pathlib import Path

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.census_query import file_sha
from rtlprep.composed_packed_casts import audit_packed_casts
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cva6_compressed_decoder import WRAPPER, verify_pinned_sources
from scripts.run_integral_conversion_chains import ROOT, load, simulate_fixture

FIXTURE = ROOT / "tests/fixtures/packed_complement.sv"
BENCH = FIXTURE.with_stem(FIXTURE.stem + "_tb")
JUMP = ROOT / "tests/fixtures/cva6/packed_jump_tb.sv"


def value(positions, read_bit):
    result = 0
    for row in positions:
        origin = row["origin"]
        if origin["kind"] == "bit":
            bit = read_bit(origin["signal"], origin["bit"]) ^ int(origin.get("inverted", False))
        else:
            bit = origin.get("value", 0)
        result |= bit << row["target_bit"]
    return result


def jump_encoding(word):
    def bit(i):
        return (word >> i) & 1

    displacement = ((bit(12) << 11) | (bit(8) << 10) | (((word >> 9) & 3) << 8)
                    | (bit(6) << 7) | (bit(7) << 6) | (bit(2) << 5) | (bit(11) << 4)
                    | (((word >> 3) & 7) << 1))
    if displacement & 2048:
        displacement -= 4096
    return (((displacement >> 20) & 1) << 31) | (((displacement >> 1) & 1023) << 21) | (
        ((displacement >> 11) & 1) << 20) | (((displacement >> 12) & 255) << 12) | 0x6f


def observe_fixture(log, positions):
    records = [tuple(int(tok, 16) for tok in row.split()[1:]) for row in log.splitlines()
               if row.startswith(b"COMPLEMENT ")]
    assert [row[:2] for row in records] == list(product(range(16), repeat=2))
    differences = 0
    mutant = [{"target_bit": r["target_bit"], "origin": {k: v for k, v in r["origin"].items() if k != "inverted"}}
              for r in positions]
    for a, b, observed in records:
        x, y = (a >> 1) & 3, (b >> 1) & 3
        expected = ((3 ^ x) << 6) | (x << 4) | ((3 ^ y) << 2) | y

        def read(signal, bit):
            return ((a >> (bit - 3)) if signal.endswith(".a") else (b >> (3 - bit))) & 1

        assert observed == expected == value(positions, read)
        differences += value(mutant, read) != expected
    assert differences == 256
    return {"vectors": len(records), "mutant_discrepancies": differences}


def run(cva6, input_dir, out):
    cva6, out = cva6.resolve(), out.resolve()
    if out.is_relative_to(cva6) or out.is_relative_to(input_dir.resolve()):
        raise ValueError("use a new report directory outside the sources and input reports")
    sources, status = verify_pinned_sources(cva6)
    assert status == "verified_exact_commit"
    manifest = load(input_dir / "completeness.json")
    assert manifest["ast_sha256"] == file_sha(input_dir / "elaborated_ast.json")
    for key in ("index", "graph"):
        source = manifest["views"][key]
        assert source["sha256"] == file_sha(input_dir / source["file"])
    ast = read_ast(input_dir / "elaborated_ast.json")
    index, graph = (load(input_dir / f"rtl_{stem}.json") for stem in ("index", "dependencies"))
    cases = [row for row in audit_capture(ast, index, graph)["items"] if row["rhs_kind"] == "Concatenation"]
    old = audit_packed_casts(ast, index, cases)
    assert old["counts"]["admitted"] == 50 and old["counts"]["refused"] == 1
    modern = audit_packed_casts(ast, index, cases, enable_complement=True)
    assert modern["counts"]["admitted"] == 51 and modern["counts"]["refused"] == 0
    owned, = [r for r in modern["items"] if r["source"]["line"] == 708]
    previous = {row["ast_path"]: row for row in old["items"] if "candidate" in row}
    assert all(previous[row["ast_path"]] == row for row in modern["items"] if row is not owned)
    candidate = owned["candidate"]
    positions = candidate["positions_lsb_first"]
    static_bit, = [b for b in positions if b["origin"].get("inverted")]
    assert (static_bit["target_bit"], static_bit["origin"]["bit"]) == (7, 15)
    port_bits = {r["target_bit"]: r["origin"]["bit"] for r in positions if r["origin"]["kind"] == "bit"}
    assert port_bits == {7: 15, **dict.fromkeys(range(12, 21), 12),
                         21: 3, 22: 4, 23: 5, 24: 11, 25: 2, 26: 7, 27: 6, 28: 9, 29: 10, 30: 8, 31: 12}
    step, = [s for s in candidate["stages"] if s["mode"] == "bitwise_not"]
    entry, = [r for r in manifest["items"] if r["ast_path"] == step["ast_path"] and r["family"] == "unary_operator"]

    out.mkdir(parents=True)
    native = out / "cva6"
    native.mkdir()
    cpu_run, log = simulate_fixture(native, WRAPPER, JUMP, dependencies=sources)
    rows = [r.split()[1:] for r in log.splitlines() if r.startswith(b"CVA6JUMP ")]
    assert len(rows) == 2048
    for n, (raw, observed, compressed, illegal) in enumerate(rows):
        word = 0xa001 | (n << 2)
        assert compressed == b"1" and illegal == b"0" and int(raw, 16) == word
        rebuilt = value(positions, lambda _, bit: (word >> bit) & 1)
        assert int(observed, 16) == jump_encoding(word) == rebuilt
    fixture_out = out / "fixture"
    fixture_out.mkdir()
    graph, index = extract(fixture_out / "static", FIXTURE.stem, [FIXTURE])
    ast = read_ast(fixture_out / "static/elaborated_ast.json")
    runs = audit_packed_casts(ast, index, audit_capture(ast, index, graph)["items"], enable_complement=True)
    assert runs["counts"]["admitted"] == runs["counts"]["refused"] == 1
    assert [row["reason"] for row in runs["items"] if "reason" in row] == ["unsupported_packed_rhs_node"]
    fixture, = [r["candidate"]["positions_lsb_first"] for r in runs["items"] if "candidate" in r]
    fixture_run, log = simulate_fixture(fixture_out, FIXTURE, BENCH)
    receipt = observe_fixture(log, fixture)
    verify_pinned_sources(cva6)
    result = {
        "scope": "binary_complemented_origin_and_discrete_cj_observation", "status": "passed",
        "cva6": {**cpu_run, "vectors": len(rows), "candidate": owned,
                 "trace_sha256": file_sha(native / "simulation.log"),
                 "reference_occurrence": entry["id"], "before": old["counts"], "after": modern["counts"]},
        "fixture": {**fixture_run, **receipt, "candidate": runs,
                    "trace_sha256": file_sha(fixture_out / "simulation.log")},
    }
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cva6", "input-dir", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.cva6, args.input_dir, args.out)
