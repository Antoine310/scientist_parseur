"""Check binary local formulas against independent encodings and mutants."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    addr = "((_ extract 1 1) addr)"
    pack = "((_ extract 25 25) word)"
    field = "((_ extract 19 15) word)"
    state = f"(ite (= {addr} #b1) #b011 #b000)"
    alu = f"(ite (= {pack} #b1) #b0111001 #b0111000)"
    set_op = f"(ite (= {field} #b00000) #b00 #b10)"
    clear_op = f"(ite (= {field} #b00000) #b00 #b11)"
    nonzero = "(or " + " ".join(
        f"(= ((_ extract {bit} {bit}) word) #b1)" for bit in range(15, 20)
    ) + ")"
    return [
        ("state", state, f"(concat #b0 {addr} {addr})", "unsat"),
        ("pack", alu, f"(bvor #b0111000 ((_ zero_extend 6) {pack}))", "unsat"),
        ("csr_set", set_op, f"(concat (ite {nonzero} #b1 #b0) #b0)", "unsat"),
        ("csr_clear", clear_op, f"(bvneg ((_ zero_extend 1) (ite {nonzero} #b1 #b0)))", "unsat"),
        ("wrong_address_bit", state, "(ite (= ((_ extract 0 0) addr) #b1) #b011 #b000)", "sat"),
        ("pack_swapped", alu, f"(ite (= {pack} #b0) #b0111001 #b0111000)", "sat"),
        ("csr_missing_bit", set_op, "(ite (= ((_ extract 18 15) word) #b0000) #b00 #b10)", "sat"),
        ("csr_set_instead_of_clear", clear_op, set_op, "sat"),
    ]


def execute(out):
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out.resolve()))
    summary = {"status": "failed", "scope": "defined_binary_local_models",
               "rtl_equivalence": "not_performed", "queries": []}
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        plan = queries()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 "(declare-fun addr () (_ BitVec 32))", "(declare-fun word () (_ BitVec 32))"]
        for name, actual, oracle, expected in plan:
            lines.extend([f'(echo "QUERY:{name}")', "(push 1)", f"(assert (distinct {actual} {oracle}))", "(check-sat)"])
            if expected == "sat":
                lines.append("(get-value (addr word))")
            lines.append("(pop 1)")
        model = run / "models.smt2"
        model.write_text("\n".join([*lines, "(exit)"]) + "\n", encoding="utf-8")
        proof = subprocess.run(["z3", "-smt2", str(model)], capture_output=True, text=True, timeout=120)
        (run / "stdout.log").write_text(proof.stdout, encoding="utf-8")
        (run / "stderr.log").write_text(proof.stderr, encoding="utf-8")
        assert proof.returncode == 0 and not proof.stderr.strip(), (proof.returncode, proof.stderr)
        blocks = proof.stdout.strip().split("QUERY:")
        assert not blocks[0].strip() and len(blocks) == len(plan) + 1
        for block, (name, _, _, expected) in zip(blocks[1:], plan):
            marker, result, *rest = block.strip().splitlines()
            row = {"name": name, "expected": expected, "result": result}
            summary["queries"].append(row)
            assert marker == name and result == expected, row
            if expected == "sat":
                witness = " ".join(rest)
                assert witness.startswith("((") and "(addr " in witness and "(word " in witness
                row["witness"] = witness
            else:
                assert not rest, rest
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR147 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    execute(parser.parse_args().out)
